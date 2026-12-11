"""Compare retrieval-only runs (eval.run --retrieval-only): one summary row per run, then every expected source whose
rank changed against the first run (the baseline).

    .venv/Scripts/python -m scripts.compare_retrieval eval/runs/2026-12-11_exp-enrich-v2-retrieval_enrich-off.jsonl \
        eval/runs/2026-12-11_exp-enrich-v2-retrieval_enrich-embed_rerank_fit.jsonl

Ranks are positions among the chunks given to the LLM; "*" = beyond the top-k (an extra chunk), "—" = not given.
In brackets, the rank among the ranked candidates. The mean rank is computed on the sources that are in the top-k
in every run, so that runs are compared on the same sources.
"""

import argparse
import json
import pathlib
import sys

from eval.run import retrieval_summary


def load(path: pathlib.Path) -> tuple[dict, dict[str, dict]]:
    with open(path, encoding="utf-8") as f:
        lines = [json.loads(line) for line in f if line.strip()]
    meta = lines[0].get("meta", {})
    if meta.get("mode") != "retrieval only (no LLM)":
        raise SystemExit(f"{path}: not a --retrieval-only run")
    return meta, {r["id"]: r for r in lines[1:]}


def _cell(s: dict, k: int) -> str:
    r = "—" if s["rank"] is None else f"{s['rank']}{'*' if s['rank'] > k else ''}"
    c = "—" if s["rank_candidates"] is None else str(s["rank_candidates"])
    return f"{r} ({c})"


def _key(s: dict) -> tuple:
    return s["rank"], s["rank_candidates"]


def main(paths: list[pathlib.Path], k: int) -> None:
    runs = [load(p) for p in paths]
    names = [m.get("enrich_v2", p.stem) for (m, _), p in zip(runs, paths)]
    base_ids = list(runs[0][1])
    if any(list(recs) != base_ids for _, recs in runs[1:]):
        raise SystemExit("the runs do not have the same question ids")

    head, *_ = retrieval_summary(list(runs[0][1].values()), k)
    print("| run | " + " | ".join(head[1:]) + " |")
    print("|---" * len(head) + "|")
    for name, (_, recs) in zip(names, runs):
        total = retrieval_summary(list(recs.values()), k)[-1]
        print(f"| {name} | " + " | ".join(str(x) for x in total[1:]) + " |")

    common = [srcs for i in base_ids for srcs in zip(*(recs[i]["sources"] for _, recs in runs))
              if all(s["rank"] and s["rank"] <= k for s in srcs)]
    if common:
        means = [round(sum(srcs[j]["rank"] for srcs in common) / len(common), 2) for j in range(len(runs))]
        print(f"\nmean rank on the {len(common)} sources in the top-{k} of every run: "
              + " · ".join(f"{n} {m}" for n, m in zip(names, means)))

    print(f"\n| # | type | source | " + " | ".join(names) + " |")
    print("|---" * (3 + len(names)) + "|")
    for i in base_ids:
        for srcs in zip(*(recs[i]["sources"] for _, recs in runs)):
            if any(_key(s) != _key(srcs[0]) for s in srcs[1:]):
                print(f"| {i} | {runs[0][1][i]['type']} | {srcs[0]['ref']} | "
                      + " | ".join(_cell(s, k) for s in srcs) + " |")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("runs", nargs="+", type=pathlib.Path, help="jsonl of --retrieval-only runs; the first is the baseline")
    p.add_argument("--top-k", type=int, default=8)
    a = p.parse_args()
    main(a.runs, a.top_k)
