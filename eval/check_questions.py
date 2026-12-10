"""Warn when an eval question copies 4 or more consecutive words from one of its source articles.

    .venv/Scripts/python -m eval.check_questions              # eval/questions.csv
    .venv/Scripts/python -m eval.check_questions other.csv

Questions must use a student's words, not the article's (docs/plan-eval-v2.md, section 3). Case, accents and
punctuation are ignored, and "dos (2) semestres" also matches "dos semestres". The heading path that the chunker
prepends is not part of the article, so it is left out. Reads data/processed/chunks.jsonl (no models, no Ollama).

A copy is only a warning (exit 0); a source that is not in the corpus is an error (exit 1).
"""
import argparse
import csv
from pathlib import Path
import re
import sys

from eval.compare import normalize, variants
from scripts.show_source import EVAL_PATH, alternatives, find, load_chunks, split_refs

MIN_WORDS = 4


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalize(text))


def copied_runs(question: str, source: str, min_words: int = MIN_WORDS) -> list[str]:
    """Runs of min_words or more consecutive words of the question found in the source, each as long as possible."""
    q = words(question)
    texts = [f" {' '.join(words(v))} " for v in variants(source)]
    runs, i = [], 0
    while i + min_words <= len(q):
        n = 0
        while i + n < len(q) and any(f" {' '.join(q[i:i + n + 1])} " in t for t in texts):
            n += 1
        if n >= min_words:
            runs.append(" ".join(q[i:i + n]))
            i += n
        else:
            i += 1
    return runs


def row_sources(row: dict) -> list[str]:
    """Every reference in expected_sources, alternatives included."""
    return [a for r in split_refs([row["expected_sources"]]) for a in alternatives(r)]


def article_text(chunk: dict) -> str:
    """Chunk text without its first line, the heading path."""
    return chunk["text"].partition("\n")[2]


def check_row(row: dict, chunks: list[dict]) -> tuple[list[tuple[str, str]], list[str]]:
    """(source, copied run) pairs and the sources that are not in the corpus."""
    copies, missing = [], []
    for ref in row_sources(row):
        hits = find(ref, chunks)
        if not hits:
            missing.append(ref)
        for c in hits:
            copies += [(ref, run) for run in copied_runs(row["question"], article_text(c))]
    return list(dict.fromkeys(copies)), missing


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv", nargs="?", type=Path, default=EVAL_PATH, help="questions file (default: eval/questions.csv)")
    args = p.parse_args()

    with open(args.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    chunks = load_chunks()
    n_copies = n_missing = 0
    for row in rows:
        copies, missing = check_row(row, chunks)
        n_copies += bool(copies)
        n_missing += len(missing)
        for ref, run in copies:
            print(f'WARNING #{row["id"]}: copies {len(run.split())} words of {ref}: "{run}"')
        for ref in missing:
            print(f"ERROR #{row['id']}: source not found in the corpus: {ref}")
    empty = sum(not row["question"].strip() for row in rows)
    print(f"{len(rows)} rows, {empty} without question, {n_copies} with copied words, {n_missing} sources not found")
    if n_missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
