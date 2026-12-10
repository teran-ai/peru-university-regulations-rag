"""Ask the RAG from the terminal.

    python ask.py "¿Qué requisitos pide la Ley 30220 para obtener el grado de bachiller?"
    python ask.py --no-rerank "..."
    python ask.py --rewrite "..."     # experiment: multi-query (LLM variants of the question, fused with RRF)
    python ask.py --answer-rules 12,13 "..."   # experiment: extra answer rules (prompts/answer_rules_es.txt)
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
    parser.add_argument("--rewrite", action="store_true", help="experiment: multi-query rewriting, fused with RRF")
    parser.add_argument("--answer-rules", metavar="N,N", help="experiment: extra answer rules, e.g. 12,13 or 13")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    from config import ANSWER_RULES, QUERY_REWRITE
    from rag.answer import answer, parse_rules, warmup

    rerank = not args.no_rerank
    warmup(rerank)                       # model loading stays out of the timings
    rules = parse_rules(args.answer_rules) if args.answer_rules else ANSWER_RULES
    result = answer(" ".join(args.question), rerank=rerank, rewrite_query=args.rewrite or QUERY_REWRITE, rules=rules)

    print(result.text)
    if result.variants:
        print("\nQuery variants:\n" + "\n".join(f"  - {v}" for v in result.variants))
    print(f"\nCoverage: {result.coverage}" + (" (names asked, none in the answer)" if result.guarded else ""))
    print(f"\nRetrieved sources ({'rerank' if rerank else 'embeddings'} score):")
    for c in result.retrieved:
        status = "in force" if c["in_force"] else "NOT IN FORCE"
        mark = "cited" if c["cited"] else "-"
        print(f"  [{c['label']}] {c['chunk_id']:<14} {c['score']:>7.3f}  {status:<12} {mark:<5}  {c['citation']}")
    rewrite = f"rewrite {result.t_rewrite:.2f}s · " if result.variants else ""
    total = result.t_rewrite + result.t_search + result.t_generate
    print(f"\nTimes: {rewrite}search {result.t_search:.2f}s · generation {result.t_generate:.2f}s · "
          f"total {total:.2f}s · prompt {result.prompt_tokens} tokens")


if __name__ == "__main__":
    main()
