"""Export the data of the public demo (web/) from the local RAG: web/data/*.json.

    .venv/Scripts/python -m scripts.export_demo           # answers the 45 questions (needs Ollama, ~5 min)
    .venv/Scripts/python -m scripts.export_demo --check   # only validates web/data (no Ollama)

Answers the approved rows of eval/questions.csv, and only those, with the adopted configuration (ADOPTED: the export
fails if config.py differs). One process, one question at a time: Ollama is never called in parallel. Each answer is
cached in eval/runs/<date>_demo-export.jsonl (not versioned), so an interrupted export resumes where it stopped.

Manual grades: a question inherits the verdict of GRADE_SOURCES only if its new answer is identical to the graded one;
otherwise it is exported "to grade" and listed at the end. The blind sets are never read for content, only to check
that none of their texts reaches web/data (find_leaks).

Writes meta.json, questions.json, chunks.json, evaluation.json and experiments.json.
"""

import argparse
import csv
from collections import Counter
from datetime import date
import json
import pathlib
import re
import sys
import time
import unicodedata

from openpyxl import load_workbook

import config
from config import ROOT
from ingest.sources import ALL_DOCS
from rag.answer import citation

SCHEMA_VERSION = 1
QUESTIONS_PATH = ROOT / "eval" / "questions.csv"          # the only questions that are published
EXPERIMENTS_PATH = ROOT / "eval" / "experiments.csv"
LOG_PATH = ROOT / "docs" / "log.md"
RESULTS_DIR = ROOT / "eval" / "results"
RUNS_DIR = ROOT / "eval" / "runs"
OUT_DIR = ROOT / "web" / "data"
# Never published: their texts must not appear in web/data (blind set consumed on 2026-12-11; names set, its test half)
PRIVATE_SETS = (ROOT / "eval" / "questions-blind.csv", ROOT / "eval" / "questions-names.csv")

# The configuration the demo shows: the defaults after the blind run (docs/log.md, 2026-12-11 · blind run - única).
ADOPTED = {
    "TOP_K": 8, "MAX_PER_DOC": 4, "EXTRA_CAP": 6, "MAX_EXTRA_CHUNKS": 2, "NAMES_GUARD": False,
    "QUERY_REWRITE": False, "ANSWER_RULES": (), "ENRICH_V2": "off", "LLM_TEMPERATURE": 0, "LLM_SEED": 42,
    "RERANK_CANDIDATES": 50, "LLM_MODEL": "gemma4:26b",
}
RERANK = True
# Graded runs of that configuration, most specific first: exp-extra graded the 22 rows that changed, the other 23 kept
# the verdict of base-v2-run1 with the same text (docs/log.md, "exp-extra calificado"). Together: 34 / 8 / 3.
GRADE_SOURCES = ("2026-12-10_exp-extra", "2026-12-10_base-v2-run1")
VERDICTS = {"✅": "ok", "⚠️": "partial", "❌": "fail"}
LAST_V1_ID = 18
# Blind run, current configuration before the names guard (docs/log.md, 2026-12-11): aggregate figures only.
BLIND = {"questions": 15, "ok": 13, "partial": 1, "fail": 1,
         "no_overlap": {"questions": 9, "ok": 7, "partial": 1, "fail": 1}}
# D4 (approved 2026-12-11): the UTP rules say "Prohibida la reproducción total o parcial": only an excerpt + the link.
EXCERPT_SCOPES = {"utp"}
EXCERPT_CHARS = 300


# ---------------------------------------------------------------- pure helpers (tested without Ollama)

def config_mismatches(cfg=config) -> list[str]:
    return [f"{k} = {getattr(cfg, k)!r}, expected {v!r}" for k, v in ADOPTED.items() if getattr(cfg, k) != v]


def load_questions(path=QUESTIONS_PATH) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f, delimiter=";") if r["verified"] == "approved"]


def load_grades(stems=GRADE_SOURCES, results_dir=RESULTS_DIR) -> dict[str, dict]:
    """id → {"verdict", "text", "source"} from the first run of stems that graded that id."""
    grades: dict[str, dict] = {}
    for stem in stems:
        ws = load_workbook(results_dir / f"{stem}.xlsx", read_only=True)["results"]
        head, *rows = list(ws.iter_rows(values_only=True))
        i_id, i_v, i_t = head.index("id"), head.index("verdict"), head.index("answer (full)")
        for r in rows:
            if r[i_v] and str(r[i_id]) not in grades:
                grades[str(r[i_id])] = {"verdict": VERDICTS[r[i_v]], "text": r[i_t], "source": stem}
    return grades


def grade_for(qid: str, text: str, grades: dict[str, dict]) -> dict:
    g = grades.get(qid)
    if g and g["text"] == text:
        return {"verdict": g["verdict"], "status": "inherited", "source": g["source"]}
    return {"verdict": None, "status": "to_grade", "source": g["source"] if g else None}


def split_terms(value: str, sep: str) -> list[str]:
    return [t.strip() for t in value.split(sep) if t.strip()]


def segment(qid: str) -> str:
    return "v1" if int(qid) <= LAST_V1_ID else "v2-nuevas"


def question_record(row: dict, rec: dict, grades: dict[str, dict]) -> dict:
    """One exported question from a row of questions.csv and the answer record of eval.run.ask."""
    retrieved = [{"rank": i, "label": x["label"], "chunk_id": x["chunk_id"], "score": x["score"],
                  "cited": x["cited"], "extra": i > config.TOP_K}
                 for i, x in enumerate(rec["retrieved"], 1)]
    c = rec["checks"]
    return {
        "id": int(row["id"]), "question": row["question"], "type": row["type"], "segment": segment(row["id"]),
        "expected_answer": row["expected_answer"],
        "expected_sources": split_terms(row["expected_sources"], ";"),
        "answer": rec["text"], "answer_llm": rec["raw"], "coverage": rec["coverage"],
        "citations": [{"citation": x["citation"], "chunk_id": x["chunk_id"]} for x in rec["retrieved"] if x["cited"]],
        "retrieved": retrieved,
        "checks": {"failed": c["failed"], "retrieval_recall": c["retrieval_recall"],
                   "citation_recall": c["citation_recall"], "sources_not_retrieved": c["sources_not_retrieved"],
                   "must_say_missing": c["must_say_missing_full"], "coverage_ok": c["coverage_ok"]},
        "grade": grade_for(row["id"], rec["text"], grades),
        "timings": {"search_s": rec["t_search"], "generate_s": rec["t_generate"]},
        "prompt_tokens": rec["prompt_tokens"],
    }


def chunk_entry(chunk: dict, scopes: dict[str, str]) -> dict:
    """Public view of a chunk. The first line of chunk text is its heading path ("Ley 30220 > … > Artículo 1")."""
    heading, _, body = chunk["text"].partition("\n")
    excerpt = scopes.get(chunk["file"]) in EXCERPT_SCOPES and len(body) > EXCERPT_CHARS
    if excerpt:
        body = body[:EXCERPT_CHARS].rsplit(" ", 1)[0] + " …"
    return {"chunk_id": chunk["chunk_id"], "doc_id": chunk["chunk_id"].rsplit("-", 1)[0],
            "citation": citation(chunk), "heading": heading, "article": chunk["article"],
            "page": chunk["page"], "page_end": chunk["page_end"], "in_force": chunk["in_force"],
            "note": chunk["note"], "text": body, "excerpt": excerpt}


def tally(verdicts: list[str | None]) -> dict:
    c = Counter(verdicts)
    return {"questions": len(verdicts), "ok": c["ok"], "partial": c["partial"], "fail": c["fail"],
            "to_grade": c[None]}


def evaluation(questions: list[dict], grades: dict[str, dict]) -> dict:
    """Official result = the manual grades of GRADE_SOURCES; "export" = the grades the exported answers carry."""
    official = [grades[str(q["id"])]["verdict"] for q in questions]
    by = lambda key: {k: tally([grades[str(q["id"])]["verdict"] for q in questions if q[key] == k])
                      for k in sorted({q[key] for q in questions})}
    checks = [q["checks"] for q in questions]
    expected = sum(len(q["expected_sources"]) for q in questions)
    missing = sum(len(c["sources_not_retrieved"]) for c in checks)
    return {
        "development": tally(official) | {"by_segment": by("segment"), "by_type": by("type")},
        "blind": BLIND,
        "export": tally([q["grade"]["verdict"] for q in questions]),
        "automatic": {"all_checks_ok": sum(not c["failed"] for c in checks), "questions": len(checks),
                      "sources_retrieved": expected - missing, "sources_expected": expected},
    }


def load_experiments(path=EXPERIMENTS_PATH, log_path=LOG_PATH) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    headings = {line[3:].rstrip("\n") for line in open(log_path, encoding="utf-8") if line.startswith("## ")}
    missing = [r["id"] for r in rows if r["log_heading"] not in headings]
    if missing:
        raise ValueError(f"experiments.csv: log_heading not found in {log_path.name} for {missing}")
    return rows


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip()


def _texts(path) -> list[str]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [t for r in csv.DictReader(f, delimiter=";") for t in (r["question"], r["expected_answer"])]


def private_texts(paths=PRIVATE_SETS, public=QUESTIONS_PATH) -> list[str]:
    """Questions and expected answers of the sets that are never published. Texts shared with the public set
    ("Los documentos no cubren esta pregunta") and short ones are left out: they are not private."""
    shared = {_norm(t) for t in _texts(public)}
    return [t for p in paths for t in _texts(p) if len(_norm(t)) >= 25 and _norm(t) not in shared]


def find_leaks(data_dir=OUT_DIR, texts=None) -> list[str]:
    """file: text for every private text found in a JSON file of data_dir."""
    texts = private_texts() if texts is None else texts
    leaks = []
    for f in sorted(pathlib.Path(data_dir).glob("*.json")):
        content = _norm(json.dumps(json.load(open(f, encoding="utf-8")), ensure_ascii=False))
        leaks += [f"{f.name}: {t[:60]}" for t in texts if _norm(t) in content]
    return leaks


# ---------------------------------------------------------------- export (needs Ollama)

def _cache_path() -> pathlib.Path:
    return RUNS_DIR / f"{date.today().isoformat()}_demo-export.jsonl"


def _load_cache(path: pathlib.Path, commit: str) -> dict[str, dict]:
    if not path.exists():
        return {}
    lines = [json.loads(line) for line in open(path, encoding="utf-8")]
    if not lines or lines[0].get("meta", {}).get("commit") != commit:
        return {}
    return {r["id"]: r for r in lines[1:]}


def answer_all(rows: list[dict], commit: str) -> tuple[dict[str, dict], float]:
    from eval.run import ask
    from rag import answer as answer_mod
    from scripts.show_source import load_chunks

    path = _cache_path()
    done = _load_cache(path, commit)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if not done:
        path.write_text(json.dumps({"meta": {"commit": commit}}) + "\n", encoding="utf-8")
    todo = [r for r in rows if r["id"] not in done]
    print(f"{len(done)} cached, {len(todo)} to answer", flush=True)
    t0 = time.perf_counter()
    if todo:
        chunks = load_chunks()
        answer_mod.warmup(RERANK)
        with open(path, "a", encoding="utf-8") as f:
            for row in todo:   # sequential on purpose: parallel requests make Ollama non-deterministic
                rec = {"id": row["id"]} | ask(row, RERANK, chunks, config.MAX_PER_DOC, False, config.TOP_K,
                                               config.ANSWER_RULES, config.PROMPT_TEMPLATE, config.EXTRA_CAP,
                                               config.NAMES_GUARD)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                done[row["id"]] = rec
                print(f"#{row['id']:>2} {rec['t_search'] + rec['t_generate']:5.1f}s", flush=True)
    return done, round(time.perf_counter() - t0, 1)


def build(rows: list[dict], records: dict[str, dict], grades: dict[str, dict], commit: str, wall_s: float) -> dict:
    from scripts.show_source import load_chunks

    questions = [question_record(r, records[r["id"]], grades) for r in rows]
    chunks = {c["chunk_id"]: c for c in load_chunks()}
    scopes = {s.file: s.scope for s in ALL_DOCS}
    used = sorted({x["chunk_id"] for q in questions for x in q["retrieved"]})
    per_doc = Counter(c["file"] for c in chunks.values())
    meta = {
        "schema_version": SCHEMA_VERSION, "generated_on": date.today().isoformat(), "commit": commit,
        "llm": config.LLM_MODEL, "embedding_model": config.EMBEDDING_MODEL, "reranker_model": config.RERANKER_MODEL,
        "config": {"top_k": config.TOP_K, "rerank_candidates": config.RERANK_CANDIDATES,
                   "max_per_doc": config.MAX_PER_DOC, "extra_cap": config.EXTRA_CAP,
                   "max_extra_chunks": config.MAX_EXTRA_CHUNKS, "names_guard": config.NAMES_GUARD,
                   "query_rewrite": config.QUERY_REWRITE, "enrich_v2": config.ENRICH_V2,
                   "temperature": config.LLM_TEMPERATURE, "seed": config.LLM_SEED, "num_ctx": config.LLM_NUM_CTX},
        "grade_sources": list(GRADE_SOURCES), "wall_time_s": wall_s,
        "corpus": [{"doc_id": s.doc_id, "document": s.document, "short": s.cite_name or s.short, "issuer": s.issuer,
                    "version_date": s.version_date, "in_force": s.in_force, "scope": s.scope, "url": s.url,
                    "chunks": per_doc[s.file], "excerpt_only": s.scope in EXCERPT_SCOPES}
                   for s in ALL_DOCS if s.available],
    }
    return {
        "meta.json": meta,
        "questions.json": questions,
        "chunks.json": {cid: chunk_entry(chunks[cid], scopes) for cid in used},
        "evaluation.json": evaluation(questions, grades),
        "experiments.json": load_experiments(),
    }


def write(files: dict[str, object], out_dir=OUT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def check_output(out_dir=OUT_DIR) -> int:
    leaks = find_leaks(out_dir)
    for leak in leaks:
        print("LEAK", leak)
    load_experiments()
    print(f"{out_dir}: {'no private text' if not leaks else f'{len(leaks)} private texts'}; experiments anchored")
    return 1 if leaks else 0


def main() -> int:
    from eval.run import git_commit

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="only validate web/data (no Ollama)")
    args = p.parse_args()
    if args.check:
        return check_output()

    bad = config_mismatches()
    if bad:
        sys.exit("config.py is not the adopted configuration:\n  " + "\n  ".join(bad))
    commit = git_commit()
    if commit.endswith("+dirty"):
        sys.exit("commit your changes first: the demo records the commit it was exported from")
    rows = load_questions()
    grades = load_grades()
    if len(grades) != len(rows):
        sys.exit(f"{len(rows)} questions, {len(grades)} graded in {GRADE_SOURCES}")

    records, wall_s = answer_all(rows, commit)
    files = build(rows, records, grades, commit, wall_s)
    write(files)
    if check_output():
        return 1
    ev = files["evaluation.json"]
    print(f"official {ev['development']['ok']}/{ev['development']['partial']}/{ev['development']['fail']} · "
          f"export {ev['export']['ok']}/{ev['export']['partial']}/{ev['export']['fail']}, "
          f"to grade {ev['export']['to_grade']}")
    for q in files["questions.json"]:
        if q["grade"]["status"] == "to_grade":
            print(f"  to grade: #{q['id']} (answer differs from {q['grade']['source']})")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
