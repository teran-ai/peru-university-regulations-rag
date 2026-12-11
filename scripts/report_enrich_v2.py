"""exp-enrich-v2 report: random chunks with their context, LLM time, and chunks over the reranker's limit.

Tokens are counted with the reranker's tokenizer on the chunk alone (with special tokens). The reranker reads
(question, chunk) in RERANKER_MAX_LENGTH tokens, so the question takes part of that window as well.
Run: python -m scripts.report_enrich_v2 [--samples 3] [--seed N]
"""

import argparse
import random
import statistics

from config import CONTEXTS_V2_PATH, RERANKER_MAX_LENGTH, RERANKER_MODEL
from ingest.enrich import enriched_text, load_contexts
from ingest.index import load_chunks


def main(samples: int, seed: int | None) -> None:
    from transformers import AutoTokenizer

    chunks = load_chunks()
    contexts = load_contexts()
    missing = [c["chunk_id"] for c in chunks if c["chunk_id"] not in contexts]
    if missing:
        raise SystemExit(f"{len(missing)} chunks without context: run python -m ingest.enrich")

    seed = random.randrange(10_000) if seed is None else seed
    print(f"== {samples} random chunks (seed {seed})")
    for c in random.Random(seed).sample(chunks, samples):
        print(f"\n[{c['chunk_id']}] {c['document']} · {c['article']}")
        print(f"context: {contexts[c['chunk_id']]['context']}")
        print(f"text:    {c['text'][:300]}{'…' if len(c['text']) > 300 else ''}")

    secs = [contexts[c["chunk_id"]]["seconds"] for c in chunks]
    print(f"\n== LLM context time ({CONTEXTS_V2_PATH.name}): total {sum(secs) / 60:.1f} min · "
          f"median {statistics.median(secs):.1f}s · max {max(secs):.1f}s")

    tok = AutoTokenizer.from_pretrained(RERANKER_MODEL)
    n = lambda s: len(tok(s)["input_ids"])
    rows = []
    for c in chunks:
        ctx = contexts[c["chunk_id"]]["context"]
        rows.append((c, n(c["text"]), n(enriched_text(ctx, c["text"])), n(ctx)))
    prefix = [r[3] for r in rows]
    print(f"\n== Tokens ({RERANKER_MODEL} tokenizer, limit {RERANKER_MAX_LENGTH}, chunk only)")
    print(f"context: median {statistics.median(prefix):.0f} · max {max(prefix)} tokens")
    over_orig = [r for r in rows if r[1] > RERANKER_MAX_LENGTH]
    over_enr = [r for r in rows if r[2] > RERANKER_MAX_LENGTH]
    only_prefix = [r for r in over_enr if r[1] <= RERANKER_MAX_LENGTH]
    print(f"over {RERANKER_MAX_LENGTH}: original {len(over_orig)} · context + text {len(over_enr)} · "
          f"only because of the prefix {len(only_prefix)}")
    for c, o, e, _ in sorted(only_prefix, key=lambda r: r[1], reverse=True):
        print(f"  {c['chunk_id']:16} {c['document'][:40]:40} {c['article'][:30]:30} {o} → {e}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--seed", type=int)
    a = p.parse_args()
    main(a.samples, a.seed)
