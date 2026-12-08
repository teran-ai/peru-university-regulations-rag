"""Print the full chunk(s) behind a source reference, with metadata, to verify the eval set by hand.

    .venv/Scripts/python -m scripts.show_source "RENATI art. 20" "Ley 30220 art. 45"
    .venv/Scripts/python -m scripts.show_source "RNGT art. 17; RNGT art. 17-A"
    .venv/Scripts/python -m scripts.show_source --eval 6          # expected_sources of row 6 of eval/questions.csv

A reference is the citation without version suffix, in the short form used in eval/questions.csv:
"Ley 30220 art. 45", "RENATI art. 20", "RNGT art. 11", "RCD 0003-2026 art. 3", "UTP v13 art. 26",
"Ley 30220 Primera Disp. Compl. Final". Case, accents, commas and dots are ignored. Reads
data/processed/chunks.jsonl (no models, no Ollama). A provision split into parts prints every part.
"""
import argparse
import csv
import difflib
import json
import re
import sys
import unicodedata

from config import CHUNKS_PATH, ROOT
from rag.answer import citation

EVAL_PATH = ROOT / "eval" / "questions.csv"
# long document names in citations → the short names used in references
_ALIASES = [("reglamento gyt utp", "utp"), ("reglamento renati", "renati")]
META_FIELDS = ["file", "document", "issuer", "article", "section", "kind", "part", "version_date", "in_force",
               "page", "page_end", "n_tokens", "note"]


def ref_key(ref: str) -> str:
    """'Reglamento RENATI, art. 20' and 'renati art 20' → 'renati art 20'."""
    s = unicodedata.normalize("NFKD", ref).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[—–]", "-", s)
    s = re.sub(r"[,.()]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for long, short in _ALIASES:
        if s.startswith(long):
            s = short + s[len(long):]
    return s


def chunk_key(meta: dict) -> str:
    """Key of a chunk: its citation without version suffix and without ', modificado/incorporado por …'."""
    core = citation(meta)[1:-1].split(" — ")[0]
    core = re.split(r", (?:modificad|incorporad)[oa] por ", core)[0]
    return ref_key(core)


def load_chunks() -> list[dict]:
    if not CHUNKS_PATH.exists():
        sys.exit(f"{CHUNKS_PATH} not found: run `python -m ingest.chunker` first")
    with open(CHUNKS_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def find(ref: str, chunks: list[dict]) -> list[dict]:
    key = ref_key(ref)
    return [c for c in chunks if chunk_key(c) == key]


def split_refs(values: list[str]) -> list[str]:
    return [r.strip() for v in values for r in v.split(";") if r.strip()]


def alternatives(ref: str) -> list[str]:
    """An expected source may accept several references, separated by " / ": "Ley 30220 art. 43 / Ley 30220 art. 45"."""
    return [a.strip() for a in ref.split(" / ") if a.strip()]


def eval_refs(row_id: str) -> tuple[str, list[str]]:
    with open(EVAL_PATH, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            if row["id"] == row_id:
                return row["question"], [a for r in split_refs([row["expected_sources"]]) for a in alternatives(r)]
    sys.exit(f"row id {row_id} not found in {EVAL_PATH}")


def show(ref: str, chunks: list[dict]) -> bool:
    hits = find(ref, chunks)
    print("=" * 100)
    if not hits:
        keys = sorted({chunk_key(c) for c in chunks})
        close = difflib.get_close_matches(ref_key(ref), keys, n=5, cutoff=0.6)
        print(f"{ref}  →  NOT FOUND" + (f"\n  did you mean: {', '.join(close)}" if close else ""))
        return False
    print(f"{ref}  →  {len(hits)} chunk(s)")
    for c in hits:
        print("-" * 100)
        print(f"{c['chunk_id']}  {citation(c)}")
        for k in META_FIELDS:
            if c.get(k) not in (None, ""):
                print(f"  {k:<13} {c[k]}")
        print()
        print(c["text"])
    print()
    return True


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("refs", nargs="*", help='references, e.g. "RENATI art. 20"; several per argument with ";"')
    p.add_argument("--eval", metavar="ID", help="show the expected_sources of this row of eval/questions.csv")
    args = p.parse_args()

    refs = split_refs(args.refs)
    if args.eval:
        question, eval_sources = eval_refs(args.eval)
        print(f"eval #{args.eval}: {question}\n")
        if not eval_sources and not refs:
            print("no expected sources for this row (e.g. out_of_scope)")
            return
        refs += eval_sources
    if not refs:
        p.error("give at least one reference or --eval ID")
    chunks = load_chunks()
    found = [show(r, chunks) for r in refs]
    if not all(found):
        sys.exit(1)


if __name__ == "__main__":
    main()
