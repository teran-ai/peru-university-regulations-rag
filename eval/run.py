"""Run the approved questions of eval/questions.csv through the RAG and measure each answer.

    python -m eval.run --rerank on  --label baseline-rerank
    python -m eval.run --rerank off --label baseline-norerank
    python -m eval.run --recheck eval/runs/<date>_<label>.jsonl   # checks again, without the LLM
    python -m eval.run --rerank on --diversity 0 --label no-diversity   # without the per-document cap (default 4)
    python -m eval.run --rerank on --rewrite --label exp-rewrite --suggest-from 2026-12-07_exp-diversity
    python -m eval.run --rerank on --top-k 8 --label exp-topk8 --suggest-from 2026-12-07_exp-diversity
    python -m eval.run --rerank on --answer-rules 12,13 --label exp-rules --suggest-from 2026-12-08_exp-topk8
    python -m eval.run --rerank on --extra-cap 0 --no-names-guard --label base-v2   # defaults before 2026-12-10
    python -m eval.run --rerank on --questions eval/questions-names.csv --split dev --label names-dev
    python -m eval.run --rerank on --prompt neutral --label base-v2-run4-neutral   # noise floor: reworded prompt
    python -m eval.run --rerank on --enrich embed_rerank --label exp-enrich-v2   # file name ends in _enrich-<mode>
    python -m eval.run --rerank on --enrich embed --retrieval-only --label exp-enrich-v2   # no LLM: sources and ranks

Writes eval/runs/<date>_<label>.jsonl (everything, not versioned) and eval/results/<date>_<label>.xlsx (sheets
"results" and "summary", versioned: the evidence of the manual grade; eval.export_verdicts copies the grades to
eval/results/verdicts.csv). The summary is split into v1 (rows 1–18, the ones the system was tuned on),
v2-nuevas (rows 19–45) and total, then by type. A question with a failed check is asked again in the SAME configuration
(--repeats times) to see whether the LLM varies. No verdict is computed: the xlsx has empty "verdict" and
"comment" columns for the manual review.

--retrieval-only searches without generating (no Ollama): for each expected source, its rank among the chunks given to
the LLM (top-k, then the extras) and among the RERANK_CANDIDATES ranked candidates. Writes the .jsonl and an .xlsx with
the sheet "retrieval".
"""

import argparse
import csv
from dataclasses import asdict
from datetime import date
import json
import pathlib
import subprocess
import sys
import time

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from config import (ANSWER_RULES, ENRICH_V2, ENRICH_V2_MODES, EXTRA_CAP, LLM_MODEL, LLM_SEED, LLM_TEMPERATURE, MAX_EXTRA_CHUNKS, MAX_PER_DOC,
                    NAMES_GUARD, NEUTRAL_PROMPT_TEMPLATE, PROMPT_TEMPLATE, QUERY_REWRITE, REWRITE_VARIANTS,
                    RERANK_CANDIDATES, ROOT, RRF_K, TOP_K)
from eval.compare import check
from rag import answer as answer_mod
from rag import search as search_mod
from rag.answer import DISCLAIMER
from scripts.show_source import EVAL_PATH, alternatives, find, load_chunks, split_refs

RUNS_DIR = ROOT / "eval" / "runs"
RESULTS_DIR = ROOT / "eval" / "results"
PROMPTS = {"default": PROMPT_TEMPLATE, "neutral": NEUTRAL_PROMPT_TEMPLATE}
VERDICTS = "✅,⚠️,❌"
LAST_V1_ID = 18   # rows 1–18 were used to tune the system; the rest were frozen before it saw them (eval/README.md)
LAST_V2_ID = 45   # ids above this belong to other files (eval/questions-names.csv): no v1 / v2 segments


def load_rows(path=EVAL_PATH, split: str | None = None) -> list[dict]:
    """Approved rows. A file with a "split" column needs one, so that the test rows are never run by accident."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter=";") if r["verified"] == "approved"]
    has_split = any("split" in r for r in rows)
    if has_split != bool(split):
        raise ValueError(f"{path}: " + ("choose --split dev or test" if has_split else "it has no split column"))
    return [r for r in rows if not split or r["split"] == split]


def git_commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    return out.stdout.strip() + ("+dirty" if dirty else "")


def _checks(c) -> dict:
    return asdict(c) | {"retrieval_recall": c.retrieval_recall, "citation_recall": c.citation_recall,
                        "coverage_ok": c.coverage_ok, "failed": c.failed()}


def ask(row: dict, rerank: bool, chunks: list[dict], max_per_doc: int | None = None, rewrite: bool = False,
        k: int = TOP_K, rules=ANSWER_RULES, template_path=PROMPT_TEMPLATE, extra_cap: int | None = EXTRA_CAP,
        names_guard: bool = NAMES_GUARD) -> dict:
    a = answer_mod.answer(row["question"], rerank=rerank, k=k, max_per_doc=max_per_doc, rewrite_query=rewrite,
                          rules=rules, template_path=template_path, extra_cap=extra_cap,
                          names_guard=names_guard)
    cited = [c for c in a.retrieved if c["cited"]]
    c = check(row, a.text, a.raw, a.retrieved, cited, a.coverage, chunks)
    return {
        "text": a.text, "raw": a.raw, "coverage": a.coverage,
        "retrieved": [{"label": x["label"], "chunk_id": x["chunk_id"], "score": round(float(x["score"]), 4),
                       "citation": x["citation"], "cited": x["cited"]} for x in a.retrieved],
        "checks": _checks(c),
        "t_search": round(a.t_search, 2), "t_generate": round(a.t_generate, 2), "prompt_tokens": a.prompt_tokens,
        **({"guarded": a.guarded} if names_guard else {}),
        **({"variants": a.variants, "t_rewrite": round(a.t_rewrite, 2)} if rewrite else {}),
    }


def run(rows: list[dict], rerank: bool, repeats: int, max_per_doc: int | None = None,
        rewrite: bool = False, k: int = TOP_K, rules=ANSWER_RULES, template_path=PROMPT_TEMPLATE,
        extra_cap: int | None = EXTRA_CAP, names_guard: bool = NAMES_GUARD) -> list[dict]:
    chunks = load_chunks()
    answer_mod.warmup(rerank)
    records = []
    for row in rows:
        first = ask(row, rerank, chunks, max_per_doc, rewrite, k, rules, template_path, extra_cap, names_guard)
        reps = []
        if first["checks"]["failed"]:
            reps = [ask(row, rerank, chunks, max_per_doc, rewrite, k, rules, template_path, extra_cap,
                        names_guard) for _ in range(repeats)]
        records.append({"id": row["id"], "type": row["type"], "question": row["question"], "row": row,
                        **first, "repeats": [{"same_text": r["text"] == first["text"],
                                              "failed": r["checks"]["failed"], "text": r["text"], "raw": r["raw"],
                                              "cited": [x["chunk_id"] for x in r["retrieved"] if x["cited"]]}
                                             for r in reps]})
        f = first["checks"]["failed"]
        rep = "" if not reps else "  repeats: " + " / ".join(
            ("same" if r["text"] == first["text"] else "DIFFERENT") + f" {r['checks']['failed'] or 'ok'}"
            for r in reps)
        print(f"#{row['id']:>2} {row['type']:<12} {_total_time(first):5.1f}s  "
              f"{'ok' if not f else 'FAILED ' + ', '.join(f)}{rep}", flush=True)
    return records


# ---------------------------------------------------------------- retrieval only (no LLM)

def _rank(ids: set[str], hits: list[dict]) -> int | None:
    """1-based position of the first hit in ids, None if absent."""
    return next((i for i, h in enumerate(hits, 1) if h["chunk_id"] in ids), None)


def source_ranks(row: dict, given: list[dict], ranked: list[dict], chunks: list[dict]) -> list[dict]:
    """For each expected source (any of its " / " alternatives): rank among the chunks given to the LLM and among the
    ranked candidates."""
    out = []
    for ref in split_refs([row["expected_sources"]]):
        ids = {c["chunk_id"] for a in alternatives(ref) for c in find(a, chunks)}
        if not ids:
            raise ValueError(f"row {row['id']}: expected source not found in the corpus: {ref}")
        out.append({"ref": ref, "rank": _rank(ids, given), "rank_candidates": _rank(ids, ranked)})
    return out


def retrieval_run(rows: list[dict], rerank: bool, k: int, max_per_doc: int | None, extra_cap: int | None) -> list[dict]:
    chunks = load_chunks()
    search_mod.warmup(rerank)
    records = []
    for row in rows:
        t0 = time.perf_counter()
        ranked = search_mod.candidates(row["question"], rerank)
        given = search_mod.select(ranked, k, max_per_doc, extra_cap)
        t = time.perf_counter() - t0
        sources = source_ranks(row, given, ranked, chunks)
        records.append({"id": row["id"], "type": row["type"], "question": row["question"], "sources": sources,
                        "given": [x["chunk_id"] for x in given], "t_search": round(t, 2)})
        shown = " · ".join(f"{s['ref']} {s['rank'] or '—'}" for s in sources) or "(no expected sources)"
        print(f"#{row['id']:>2} {row['type']:<12} {shown}", flush=True)
    return records


def retrieval_summary(records: list[dict], k: int) -> list[list]:
    """Per segment: expected sources in the top-k and among all chunks given to the LLM, rows with every source in
    the top-k, mean rank of the sources found in the top-k."""
    head = ["segment", "rows", "sources", f"in top-{k}", "given (top-k + extra)", f"rows all in top-{k}",
            f"mean rank (in top-{k})"]
    out = [head]
    for name, recs in segments(records):
        recs = [r for r in recs if r["sources"]]
        srcs = [s for r in recs for s in r["sources"]]
        in_k = [s for s in srcs if s["rank"] and s["rank"] <= k]
        out.append([name, len(recs), len(srcs), len(in_k), sum(1 for s in srcs if s["rank"]),
                    sum(1 for r in recs if all(s["rank"] and s["rank"] <= k for s in r["sources"])),
                    round(sum(s["rank"] for s in in_k) / len(in_k), 2) if in_k else None])
    return out


def write_retrieval_xlsx(path, records: list[dict], meta: dict, k: int) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "retrieval"
    ws.append(["id", "type", "question", "expected source", f"rank (given; ≤{k} = top-{k})", "rank (candidates)"])
    for r in records:
        for s in r["sources"] or [{"ref": "", "rank": None, "rank_candidates": None}]:
            ws.append([int(r["id"]), r["type"], r["question"], s["ref"], s["rank"], s["rank_candidates"]])
    for col, w in zip("ABCDEF", (5, 12, 70, 34, 14, 14)):
        ws.column_dimensions[col].width = w
    sm = wb.create_sheet("summary")
    for row in retrieval_summary(records, k):
        sm.append(row)
    sm.append([])
    for key, v in meta.items():
        sm.append([key, str(v)])
    sm.column_dimensions["A"].width = 30
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _total_time(r: dict) -> float:
    return r.get("t_rewrite", 0) + r["t_search"] + r["t_generate"]


def _raw_from_text(text: str) -> str:
    """For repeats saved without the LLM text: the answer without the disclaimer and the "Nota (…): …" lines the
    code appends (citations stay normalized: close enough for the term checks)."""
    lines = text.replace(DISCLAIMER, "").rstrip().split("\n")
    while lines and (lines[-1].startswith("Nota (") or not lines[-1].strip()):
        lines.pop()
    return "\n".join(lines)


def recheck(path) -> None:
    """Checks a saved run again with the current questions.csv and comparator. No LLM, no search: same answers."""
    with open(path, encoding="utf-8") as f:
        meta, *records = [json.loads(line) for line in f]
    meta = meta["meta"]
    rows = {r["id"]: r for r in load_rows()}
    chunks = load_chunks()
    by_id = {c["chunk_id"]: c for c in chunks}
    approx = 0
    for r in records:
        row = rows[r["id"]]
        retrieved = [by_id[x["chunk_id"]] for x in r["retrieved"]]
        cited = [by_id[x["chunk_id"]] for x in r["retrieved"] if x["cited"]]
        r["row"] = row
        r["checks"] = _checks(check(row, r["text"], r["raw"], retrieved, cited, r["coverage"], chunks))
        for x in r["repeats"]:  # same search as the first answer (retrieval does not vary)
            if "raw" not in x:
                approx += 1
            raw = x.get("raw") or _raw_from_text(x["text"])
            rep_cited = ([by_id[i] for i in x["cited"]] if "cited" in x
                         else answer_mod.cited_chunks(raw, retrieved))  # notes not counted, as in finalize()
            x["failed"] = check(row, x["text"], raw, retrieved, rep_cited, answer_mod.coverage(raw), chunks).failed()
        print(f"#{r['id']:>2} {r['type']:<12} {'ok' if not r['checks']['failed'] else 'FAILED ' + ', '.join(r['checks']['failed'])}")
    meta["rechecked"] = f"{date.today().isoformat()} · commit {git_commit()} · questions.csv and comparator at that commit"
    if approx:
        meta["rechecked"] += f" · {approx} repeat(s) saved without LLM text: rebuilt from the full answer"
    with open(path, "w", encoding="utf-8") as f:
        for item in [{"meta": meta}, *records]:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    xlsx = RESULTS_DIR / (pathlib.Path(path).stem + ".xlsx")
    write_xlsx(xlsx, records, meta)
    print(f"→ {path}\n→ {xlsx}")


def suggest_from(records: list[dict], base_stem: str) -> None:
    """Rows identical to the baseline run (same retrieved chunks and same full answer) get the baseline's manual
    verdict as "suggested"; the rest are marked as changed and left for the manual review."""
    with open(RUNS_DIR / f"{base_stem}.jsonl", encoding="utf-8") as f:
        base = {r["id"]: r for r in (json.loads(line) for line in f) if "id" in r}
    ws = load_workbook(RESULTS_DIR / f"{base_stem}.xlsx")["results"]
    head = [c.value for c in ws[1]]
    verdict = {str(row[head.index("id")]): row[head.index("verdict")] for row in ws.iter_rows(min_row=2, values_only=True)}
    for r in records:
        b = base.get(r["id"])
        changes = [] if b else ["not in baseline"]
        if b and [x["chunk_id"] for x in b["retrieved"]] != [x["chunk_id"] for x in r["retrieved"]]:
            changes.append("retrieved chunks")
        if b and b["text"] != r["text"]:
            changes.append("answer text")
        r["vs_baseline"] = f"same as {base_stem}" if not changes else "changed: " + ", ".join(changes)
        r["suggested"] = verdict.get(r["id"]) if not changes else None
        r["to_grade"] = not b or b["text"] != r["text"] or b["checks"]["failed"] != r["checks"]["failed"]


# ---------------------------------------------------------------- xlsx

def _pct(x: float | None) -> str | float:
    return "—" if x is None else round(x, 3)


def _joined(items: list[str]) -> str:
    return " | ".join(items)


RESULT_COLUMNS = [  # (header, width, value)
    ("id", 5, lambda r: int(r["id"])),
    ("type", 12, lambda r: r["type"]),
    ("question", 40, lambda r: r["question"]),
    ("expected_answer", 45, lambda r: r["row"]["expected_answer"]),
    ("answer (full)", 70, lambda r: r["text"]),
    ("answer (LLM only)", 50, lambda r: r["raw"]),
    ("checks_failed", 22, lambda r: _joined(r["checks"]["failed"])),
    ("must_say", 22, lambda r: r["row"]["must_say"]),
    ("must_say missing (full)", 18, lambda r: _joined(r["checks"]["must_say_missing_full"])),
    ("must_say missing (LLM)", 18, lambda r: _joined(r["checks"]["must_say_missing_raw"])),
    ("must_not_say", 16, lambda r: r["row"]["must_not_say"]),
    ("must_not_say found (full)", 16, lambda r: _joined(r["checks"]["must_not_say_found_full"])),
    ("must_not_say found (LLM)", 16, lambda r: _joined(r["checks"]["must_not_say_found_raw"])),
    ("expected_sources", 28, lambda r: r["row"]["expected_sources"]),
    ("retrieval_recall", 10, lambda r: _pct(r["checks"]["retrieval_recall"])),
    ("not retrieved", 22, lambda r: _joined(r["checks"]["sources_not_retrieved"])),
    ("citation_recall", 10, lambda r: _pct(r["checks"]["citation_recall"])),
    ("not cited", 22, lambda r: _joined(r["checks"]["sources_not_cited"])),
    ("coverage", 9, lambda r: r["coverage"]),
    ("coverage expected", 9, lambda r: r["checks"]["coverage_expected"]),
    ("citations", 40, lambda r: "\n".join(x["citation"] for x in r["retrieved"] if x["cited"])),
    ("retrieved (id · score · cited)", 40, lambda r: "\n".join(
        f"[{x['label']}] {x['chunk_id']} · {x['score']:.3f}{' · cited' if x['cited'] else ''}"
        for x in r["retrieved"])),
    ("repeats (same config)", 30, lambda r: "\n".join(
        f"{'same text' if x['same_text'] else 'DIFFERENT text'}: {', '.join(x['failed']) or 'all checks ok'}"
        for x in r["repeats"])),
    ("query variants", 50, lambda r: "\n".join(r.get("variants", []))),
    ("t_rewrite (s)", 8, lambda r: r.get("t_rewrite")),
    ("t_search (s)", 8, lambda r: r["t_search"]),
    ("t_generate (s)", 8, lambda r: r["t_generate"]),
    ("prompt_tokens", 8, lambda r: r["prompt_tokens"]),
    ("vs baseline", 22, lambda r: r.get("vs_baseline")),
    ("suggested", 9, lambda r: r.get("suggested")),
    ("verdict", 9, lambda r: None),
    ("comment", 40, lambda r: None),
]

HEAD = Font(bold=True)
HEAD_FILL = PatternFill("solid", fgColor="DDE4EE")
MANUAL_FILL = PatternFill("solid", fgColor="FFF5CC")
WRAP = Alignment(wrap_text=True, vertical="top")


def _mean(xs: list) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def segments(records: list[dict]) -> list[tuple[str, list[dict]]]:
    """v1 / v2-nuevas / total; a segment without rows (e.g. with --ids) is left out."""
    v1 = [r for r in records if int(r["id"]) <= LAST_V1_ID]
    v2 = [r for r in records if LAST_V1_ID < int(r["id"]) <= LAST_V2_ID]
    return [(name, rs) for name, rs in (("v1 (1–18)", v1), ("v2-nuevas (19–45)", v2), ("total", records)) if rs]


def _summary_rows(records: list[dict]) -> list[list]:
    groups = segments(records) + [(t, [r for r in records if r["type"] == t])
                                  for t in dict.fromkeys(r["type"] for r in records)]
    rows = [["group", "n", "must_say ok (full)", "must_say ok (LLM)", "must_not_say ok (full)",
             "must_not_say ok (LLM)", "retrieval_recall (mean)", "citation_recall (mean)", "coverage ok",
             "all checks ok", "varied on repeat", "mean time (s)"]]
    for name, rs in groups:
        ck = [r["checks"] for r in rs]
        rows.append([
            name, len(rs),
            sum(not c["must_say_missing_full"] for c in ck), sum(not c["must_say_missing_raw"] for c in ck),
            sum(not c["must_not_say_found_full"] for c in ck), sum(not c["must_not_say_found_raw"] for c in ck),
            _pct(_mean([c["retrieval_recall"] for c in ck])), _pct(_mean([c["citation_recall"] for c in ck])),
            sum(c["coverage_ok"] for c in ck), sum(not c["failed"] for c in ck),
            sum(any(not x["same_text"] for x in r["repeats"]) for r in rs),
            round(_mean([_total_time(r) for r in rs]), 2),
        ])
    return rows


def _type_by_segment_rows(records: list[dict]) -> list[list]:
    """Each type in v1 next to the same type in v2-nuevas: a drop within a type points to overfitting, a low value
    in both to a hard type."""
    halves = [(name, [r for r in records if (int(r["id"]) <= LAST_V1_ID) == is_v1])
              for name, is_v1 in (("v1", True), ("v2-nuevas", False))]
    rows = [["type"] + [f"{name} {h}" for name, _ in halves
                        for h in ("n", "all checks ok", "must_say ok", "coverage ok", "retrieval_recall")]]
    for t in dict.fromkeys(r["type"] for r in records):
        line = [t]
        for _, half in halves:
            ck = [r["checks"] for r in half if r["type"] == t]
            line += [len(ck), sum(not c["failed"] for c in ck), sum(not c["must_say_missing_full"] for c in ck),
                     sum(c["coverage_ok"] for c in ck), _pct(_mean([c["retrieval_recall"] for c in ck]))]
        rows.append(line)
    return rows


def write_xlsx(path, records: list[dict], meta: dict, only_changed: bool = False) -> None:
    """only_changed: the sheet "results" keeps only the rows whose answer or failed checks differ from the baseline
    (see suggest_from); the sheet "summary" always covers the whole run."""
    shown = [r for r in records if r["to_grade"]] if only_changed else records
    # "vs baseline"/"suggested" only for a run compared with a baseline; the variant columns only for a --rewrite run
    columns = [c for c in RESULT_COLUMNS
               if (c[0] not in ("vs baseline", "suggested") or any("suggested" in r for r in records))
               and (c[0] not in ("query variants", "t_rewrite (s)") or any("variants" in r for r in records))]
    wb = Workbook()
    ws = wb.active
    ws.title = "results"
    ws.append([h for h, _, _ in columns])
    for r in shown:
        ws.append([f(r) for _, _, f in columns])
    for i, (h, width, _) in enumerate(columns, start=1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = width
        ws[f"{col}1"].font, ws[f"{col}1"].fill = HEAD, (MANUAL_FILL if h in ("verdict", "comment") else HEAD_FILL)
        for cell in ws[col][1:]:
            cell.alignment = WRAP
            if h in ("verdict", "comment"):
                cell.fill = MANUAL_FILL
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    verdict_col = get_column_letter([h for h, _, _ in columns].index("verdict") + 1)
    dv = DataValidation(type="list", formula1=f'"{VERDICTS}"', allow_blank=True)
    dv.add(f"{verdict_col}2:{verdict_col}{len(shown) + 1}")
    ws.add_data_validation(dv)

    sm = wb.create_sheet("summary")
    for k, v in meta.items():
        sm.append([k, v])
    sm.append([])
    first = sm.max_row + 1
    for row in _summary_rows(records):
        sm.append(row)
    for cell in sm[first]:
        cell.font, cell.fill = HEAD, HEAD_FILL
    if len(segments(records)) > 1:
        sm.append([])
        first = sm.max_row + 1
        for row in _type_by_segment_rows(records):
            sm.append(row)
        for cell in sm[first]:
            cell.font, cell.fill = HEAD, HEAD_FILL
    sm.append([])
    sm.append(["manual verdict (from sheet results)", "count"])
    for cell in sm[sm.max_row]:
        cell.font, cell.fill = HEAD, MANUAL_FILL
    rng = f"results!{verdict_col}2:{verdict_col}{len(shown) + 1}"
    for v in VERDICTS.split(","):
        sm.append([v, f'=COUNTIF({rng},"{v}")'])
    sm.append(["not graded", f'=COUNTBLANK({rng})'])
    sm.column_dimensions["A"].width = 34
    for col in "BCDEFGHIJKL":
        sm.column_dimensions[col].width = 14
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rerank", choices=["on", "off"])
    p.add_argument("--label", help="e.g. baseline-rerank")
    p.add_argument("--recheck", metavar="JSONL", help="check a saved run again, without the LLM")
    p.add_argument("--repeats", type=int, default=2, help="extra runs of a question with a failed check")
    p.add_argument("--ids", help="only these row ids, comma separated (for a quick check)")
    p.add_argument("--diversity", type=int, metavar="N", default=MAX_PER_DOC,
                   help=f"at most N chunks per document in top-k (default {MAX_PER_DOC}; 0 = off)")
    p.add_argument("--top-k", type=int, metavar="K", default=TOP_K,
                   help=f"chunks given to the LLM (default {TOP_K})")
    p.add_argument("--rewrite", action="store_true", default=QUERY_REWRITE,
                   help=f"experiment: the LLM writes {REWRITE_VARIANTS} variants of the question, fused with RRF")
    p.add_argument("--answer-rules", metavar="N,N", default=",".join(map(str, ANSWER_RULES)),
                   help="experiment: extra answer rules from prompts/answer_rules_es.txt, e.g. 12,13 or 13")
    p.add_argument("--prompt", choices=list(PROMPTS), default="default",
                   help="noise floor: 'neutral' = the base rules reworded, same meaning (prompts/answer_es_neutral.txt)")
    p.add_argument("--suggest-from", metavar="STEM", help="baseline run (e.g. 2026-12-07_baseline-rerank): copy its "
                   "manual verdict to the column 'suggested' for identical rows")
    p.add_argument("--only-changed", action="store_true", help="with --suggest-from: the sheet 'results' has only the "
                   "rows whose answer or failed checks changed")
    p.add_argument("--extra-cap", type=int, metavar="N", default=EXTRA_CAP,
                   help=f"add up to {MAX_EXTRA_CHUNKS} chunks that a cap of N per document would let in "
                   f"(default {EXTRA_CAP}; 0 = off; not applied with --rewrite)")
    p.add_argument("--names-guard", action=argparse.BooleanOptionalAction, default=NAMES_GUARD,
                   help="'not covered' by code when names are asked and none is given (rag/names_guard.py)")
    p.add_argument("--questions", type=pathlib.Path, default=EVAL_PATH, help="questions file")
    p.add_argument("--split", choices=["dev", "test"], help="only these rows, for a file with a split column")
    p.add_argument("--enrich", choices=ENRICH_V2_MODES, help=f"exp-enrich-v2 mode (default {ENRICH_V2!r} from "
                   "config.py); when given, the file name ends in _enrich-<mode>")
    p.add_argument("--retrieval-only", action="store_true", help="search only, no LLM: ranks of the expected sources")
    args = p.parse_args()
    if args.recheck:
        return recheck(args.recheck)
    if not (args.rerank and args.label):
        p.error("--rerank and --label are required (or use --recheck)")
    if args.only_changed and not args.suggest_from:
        p.error("--only-changed needs --suggest-from")
    if args.retrieval_only and (args.rewrite or args.suggest_from):
        p.error("--retrieval-only does not support --rewrite or --suggest-from")
    if args.enrich:
        search_mod.ENRICH_V2 = args.enrich

    rows = load_rows(args.questions, args.split)
    if args.ids:
        wanted = set(args.ids.split(","))
        rows = [r for r in rows if r["id"] in wanted]
    rerank = args.rerank == "on"
    rules = answer_mod.parse_rules(args.answer_rules)
    answer_mod.extra_rules(rules)   # fail now on an unknown rule number
    stem = f"{date.today().isoformat()}_{args.label}" + (f"_enrich-{args.enrich}" if args.enrich else "")
    meta = {"label": args.label, "date": date.today().isoformat(), "commit": git_commit(), "llm": LLM_MODEL,
            "temperature": LLM_TEMPERATURE, "seed": LLM_SEED, "rerank": args.rerank, "top_k": args.top_k,
            "rerank_candidates": RERANK_CANDIDATES if (rerank or args.diversity) else "—", "questions": len(rows),
            "max_per_doc": args.diversity or "—",
            "extra_cap": f"{args.extra_cap} (up to {MAX_EXTRA_CHUNKS} more chunks)"
                         if args.extra_cap and not args.rewrite else "off",
            "rewrite": f"on ({REWRITE_VARIANTS} variants, RRF k={RRF_K})" if args.rewrite else "off",
            "answer_rules": ",".join(map(str, rules)) or "off",
            "names_guard": "on" if args.names_guard else "off",
            "questions file": args.questions.name + (f" ({args.split})" if args.split else ""),
            "prompt": PROMPTS[args.prompt].name, "repeats on failure": args.repeats,
            "enrich_v2": search_mod.enrich_mode()}
    if args.retrieval_only:
        for key in ("llm", "temperature", "seed", "answer_rules", "names_guard", "prompt", "repeats on failure"):
            meta.pop(key)
        meta["mode"] = "retrieval only (no LLM)"
    if args.suggest_from:
        meta["suggested from"] = args.suggest_from + " (manual verdict copied only for identical rows)"
    print(" · ".join(f"{k} {v}" for k, v in meta.items()), flush=True)

    if args.retrieval_only:
        return _retrieval_main(rows, rerank, args, meta, stem)

    t0 = time.perf_counter()
    records = run(rows, rerank, args.repeats, args.diversity, args.rewrite, args.top_k, rules,
                  PROMPTS[args.prompt], args.extra_cap, args.names_guard)
    if args.suggest_from:
        suggest_from(records, args.suggest_from)
    meta["wall time (s)"] = round(time.perf_counter() - t0, 1)

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    jsonl = RUNS_DIR / f"{stem}.jsonl"
    with open(jsonl, "w", encoding="utf-8") as f:
        f.write(json.dumps({"meta": meta}, ensure_ascii=False) + "\n")
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    xlsx = RESULTS_DIR / f"{stem}.xlsx"
    write_xlsx(xlsx, records, meta, args.only_changed)
    head, *body = _summary_rows(records)
    for row in body[:len(segments(records))]:
        print(f"{row[0]}: " + " · ".join(f"{h} {v}" for h, v in zip(head[1:], row[1:])))
    print(f"→ {jsonl}\n→ {xlsx}")


def _retrieval_main(rows: list[dict], rerank: bool, args, meta: dict, stem: str) -> None:
    t0 = time.perf_counter()
    records = retrieval_run(rows, rerank, args.top_k, args.diversity, args.extra_cap)
    meta["wall time (s)"] = round(time.perf_counter() - t0, 1)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    jsonl = RUNS_DIR / f"{stem}.jsonl"
    with open(jsonl, "w", encoding="utf-8") as f:
        f.write(json.dumps({"meta": meta}, ensure_ascii=False) + "\n")
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    xlsx = RESULTS_DIR / f"{stem}.xlsx"
    write_retrieval_xlsx(xlsx, records, meta, args.top_k)
    head, *body = retrieval_summary(records, args.top_k)
    for row in body:
        print(f"{row[0]}: " + " · ".join(f"{h} {v}" for h, v in zip(head[1:], row[1:])))
    print(f"→ {jsonl}\n→ {xlsx}")


if __name__ == "__main__":
    main()
