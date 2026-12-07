"""Ask the RAG from the terminal.

    python ask.py "¿Qué requisitos pide la Ley 30220 para obtener el grado de bachiller?"
    python ask.py --no-rerank "..."
"""

import argparse
import os
import sys

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the Peruvian university regulations RAG.")
    parser.add_argument("question", nargs="+", help="question in Spanish")
    parser.add_argument("--no-rerank", action="store_true", help="embeddings only, no reranker")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    from rag.answer import answer, warmup

    rerank = not args.no_rerank
    warmup(rerank)                       # model loading stays out of the timings
    result = answer(" ".join(args.question), rerank=rerank)

    print(result.text)
    print(f"\nCoverage: {result.coverage}")
    print(f"\nRetrieved sources ({'rerank' if rerank else 'embeddings'} score):")
    for c in result.retrieved:
        status = "in force" if c["in_force"] else "NOT IN FORCE"
        mark = "cited" if c["cited"] else "-"
        print(f"  [{c['label']}] {c['chunk_id']:<14} {c['score']:>7.3f}  {status:<12} {mark:<5}  {c['citation']}")
    print(f"\nTimes: search {result.t_search:.2f}s · generation {result.t_generate:.2f}s · "
          f"total {result.t_search + result.t_generate:.2f}s · prompt {result.prompt_tokens} tokens")


if __name__ == "__main__":
    main()
