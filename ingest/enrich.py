"""exp-enrich-v2: 1-2 sentences of context per chunk, written by the local LLM (Contextual Retrieval).

The prompt gets only the document's metadata (title, short name, issuer) and the chunk: never the eval set.
Contexts are cached in CONTEXTS_V2_PATH, one JSON line per chunk, written as they come, so a cut run resumes where
it stopped. A cached context is reused only if the chunk text and the prompt are unchanged (sha256 of both).
Run in a single process: Ollama is not deterministic under concurrent requests (docs/log.md, exp-enrich).
Run: python -m ingest.enrich [--redo ID,ID]      then: python -m ingest.index --enrich-v2
--redo regenerates those chunks even if cached (e.g. after raising CONTEXT_NUM_PREDICT); --cut lists contexts that
do not end a sentence.
"""

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request

from config import (CONTEXT_NUM_PREDICT, CONTEXT_PROMPT, CONTEXTS_V2_PATH, LLM_MODEL, LLM_NUM_CTX, LLM_SEED,
                    LLM_TEMPERATURE, LLM_THINK, LLM_TIMEOUT_S, OLLAMA_URL)
from ingest.sources import ALL_DOCS

_SPECS = {s.file: s for s in ALL_DOCS}


class ContextError(RuntimeError):
    pass


def context_prompt(chunk: dict, template: str) -> str:
    spec = _SPECS[chunk["file"]]
    return (template.replace("{documento}", spec.document).replace("{nombre_corto}", spec.cite_name)
            .replace("{emisor}", spec.issuer).replace("{fragmento}", chunk["text"]))


def fingerprint(chunk: dict, template: str) -> str:
    return hashlib.sha256((template + "\0" + chunk["text"]).encode("utf-8")).hexdigest()[:16]


def clean(raw: str) -> str:
    """One line, no surrounding quotes."""
    return " ".join(raw.split()).strip().strip('"“”').strip()


def enriched_text(context: str, text: str) -> str:
    """What is embedded (and, in mode embed_rerank, what the reranker reads)."""
    return f"{context}\n\n{text}" if context else text


def call_context_llm(prompt: str) -> str:
    body = json.dumps({
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": LLM_THINK,
        "options": {"temperature": LLM_TEMPERATURE, "seed": LLM_SEED, "num_ctx": LLM_NUM_CTX,
                    "num_predict": CONTEXT_NUM_PREDICT},
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_S) as r:
            data = json.loads(r.read())
    except urllib.error.URLError as e:
        raise ContextError(f"Ollama at {OLLAMA_URL} with {LLM_MODEL!r} failed: {e}") from e
    return clean(data["message"]["content"])


def load_contexts(path=CONTEXTS_V2_PATH) -> dict[str, dict]:
    """chunk_id → cached row (the last line wins)."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    return {r["chunk_id"]: r for r in rows}


def is_cut(context: str) -> bool:
    """True when the context does not end a sentence (the LLM hit CONTEXT_NUM_PREDICT)."""
    return not context.rstrip().endswith((".", ")", "»", "”"))


def enrich(chunks: list[dict], path=CONTEXTS_V2_PATH, llm=call_context_llm, redo: set[str] = frozenset()) -> dict[str, dict]:
    template = CONTEXT_PROMPT.read_text(encoding="utf-8")
    cache = load_contexts(path)
    todo = [c for c in chunks
            if c["chunk_id"] in redo or cache.get(c["chunk_id"], {}).get("sha") != fingerprint(c, template)]
    print(f"{len(chunks)} chunks · {len(chunks) - len(todo)} cached · {len(todo)} to generate")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for i, c in enumerate(todo, 1):
            t0 = time.perf_counter()
            context = llm(context_prompt(c, template))
            row = {"chunk_id": c["chunk_id"], "sha": fingerprint(c, template), "context": context,
                   "seconds": round(time.perf_counter() - t0, 2), "model": LLM_MODEL,
                   "num_predict": CONTEXT_NUM_PREDICT}
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            cache[c["chunk_id"]] = row
            if i % 25 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}  last {row['seconds']:.1f}s  {c['chunk_id']}")
    return cache


if __name__ == "__main__":
    from ingest.index import load_chunks

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--redo", metavar="ID,ID", default="", help="regenerate these chunk ids even if cached")
    p.add_argument("--cut", action="store_true", help="only list the cached contexts that do not end a sentence")
    args = p.parse_args()
    if args.cut:
        print(",".join(cid for cid, r in load_contexts().items() if is_cut(r["context"])))
        raise SystemExit
    t0 = time.perf_counter()
    rows = enrich(load_chunks(), redo={x for x in args.redo.split(",") if x})
    empty = [cid for cid, r in rows.items() if not r["context"]]
    cut = [cid for cid, r in rows.items() if is_cut(r["context"])]
    print(f"done in {time.perf_counter() - t0:.0f}s → {CONTEXTS_V2_PATH}" + (f" · EMPTY: {empty}" if empty else "")
          + (f" · CUT: {cut}" if cut else ""))
