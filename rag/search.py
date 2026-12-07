"""Retrieval: bge-m3 embeddings → Chroma top RERANK_CANDIDATES → bge-reranker-v2-m3 → top k.

score = reranker score with rerank (higher is better), cosine similarity (1 - distance) without it.
"""

from functools import lru_cache
import os

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from config import (EMBEDDING_MODEL, MAX_PER_DOC, RERANK_CANDIDATES, RERANKER_MAX_LENGTH, RERANKER_MODEL, TOP_K,
                    embedding_device)
from ingest.index import open_collection


def _model_kwargs() -> dict:
    """fp16 on GPU: the LLM shares the 24 GB card; with both models in fp32 (5.1 GiB) Windows spilled to shared
    memory and generation went from ~3 s to ~60 s. fp16 (2.1 GiB) gave the same top-5 on the smoke questions."""
    return {"model_kwargs": {"torch_dtype": "float16"}} if embedding_device() == "cuda" else {}


def _release_gpu_cache() -> None:
    if embedding_device() == "cuda":
        import torch
        torch.cuda.empty_cache()   # hand the activations' memory back before the LLM runs


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, device=embedding_device(), **_model_kwargs())


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANKER_MODEL, max_length=RERANKER_MAX_LENGTH, device=embedding_device(),
                        **_model_kwargs())


@lru_cache(maxsize=1)
def _collection():
    return open_collection()


def warmup(rerank: bool = True) -> None:
    """Load models and index outside any timer."""
    _collection()
    _embedder().encode(["warmup"], normalize_embeddings=True)
    if rerank:
        _reranker().predict([("warmup", "warmup")])
    _release_gpu_cache()


def cap_per_document(hits: list[dict], k: int, max_per_doc: int | None) -> list[dict]:
    """Top-k of hits (best first) with at most max_per_doc chunks of the same file. If the other documents do not
    have enough candidates, the skipped chunks fill the remaining places in their order: always k results."""
    if not max_per_doc:
        return hits[:k]
    kept, skipped, per_doc = [], [], {}
    for h in hits:
        if per_doc.get(h["file"], 0) < max_per_doc:
            kept.append(h)
            per_doc[h["file"]] = per_doc.get(h["file"], 0) + 1
        else:
            skipped.append(h)
        if len(kept) == k:
            return kept
    return kept + skipped[: k - len(kept)]


def search(question: str, k: int = TOP_K, rerank: bool = True, max_per_doc: int | None = MAX_PER_DOC) -> list[dict]:
    """Top-k chunks: {chunk_id, text, score, **metadata}, best first. max_per_doc: see cap_per_document."""
    n = max(k, RERANK_CANDIDATES) if (rerank or max_per_doc) else k
    vector = _embedder().encode([question], normalize_embeddings=True).tolist()
    res = _collection().query(query_embeddings=vector, n_results=n)
    hits = [
        {"chunk_id": cid, "text": doc, "score": 1 - dist, **meta}
        for cid, doc, dist, meta in zip(res["ids"][0], res["documents"][0], res["distances"][0], res["metadatas"][0])
    ]
    if rerank:
        scores = _reranker().predict([(question, h["text"]) for h in hits])
        for h, s in zip(hits, scores):
            h["score"] = float(s)
        hits.sort(key=lambda h: h["score"], reverse=True)
    _release_gpu_cache()
    return cap_per_document(hits, k, max_per_doc)
