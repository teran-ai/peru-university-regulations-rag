"""Embed data/processed/chunks.jsonl with BAAI/bge-m3 and store it in a persistent Chroma collection.

The collection is recreated on every run (reproducible). The model name and dimension are stored in the
collection metadata; open_collection() refuses to read an index built with another model, because vectors
from different models do not raise errors, they just return bad results.
With --enrich-v2 it builds COLLECTION_V2 instead (exp-enrich-v2): the cached LLM context of each chunk
(ingest/enrich.py) is embedded as context + "\n\n" + text and stored in the metadata as "context"; the stored
document stays the original text, which is what the answering LLM gets. COLLECTION is not touched.
Run: python -m ingest.index [--enrich-v2]
"""

import argparse
import json
import os
import time

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

import chromadb

from config import (CHUNKS_PATH, COLLECTION, COLLECTION_V2, EMBEDDING_BATCH_SIZE, EMBEDDING_MODEL, INDEX_DIR,
                    embedding_device)

METADATA_KEYS = ("file", "document", "issuer", "article", "version_date", "in_force", "page", "page_end",
                 "section", "kind", "part", "note", "n_tokens")


class ModelMismatch(RuntimeError):
    pass


def load_chunks() -> list[dict]:
    with CHUNKS_PATH.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def open_collection(name: str = COLLECTION):
    client = chromadb.PersistentClient(path=str(INDEX_DIR))
    collection = client.get_collection(name)
    model = (collection.metadata or {}).get("embedding_model")
    if model != EMBEDDING_MODEL:
        raise ModelMismatch(f"collection '{name}' was built with {model!r}, config.py says {EMBEDDING_MODEL!r}: "
                            f"run python -m ingest.index")
    return collection


def build_index(enrich_v2: bool = False) -> None:
    from sentence_transformers import SentenceTransformer

    chunks = load_chunks()
    name, texts, extra = COLLECTION, [c["text"] for c in chunks], [{} for _ in chunks]
    if enrich_v2:
        from ingest.enrich import enriched_text, load_contexts
        contexts = load_contexts()
        missing = [c["chunk_id"] for c in chunks if c["chunk_id"] not in contexts]
        if missing:
            raise SystemExit(f"{len(missing)} chunks without context (e.g. {missing[:3]}): run python -m ingest.enrich")
        name = COLLECTION_V2
        texts = [enriched_text(contexts[c["chunk_id"]]["context"], c["text"]) for c in chunks]
        extra = [{"context": contexts[c["chunk_id"]]["context"]} for c in chunks]

    device = embedding_device()
    t0 = time.perf_counter()
    model = SentenceTransformer(EMBEDDING_MODEL, device=device)
    t_load = time.perf_counter() - t0

    t0 = time.perf_counter()
    vectors = model.encode(texts, batch_size=EMBEDDING_BATCH_SIZE,
                           normalize_embeddings=True, show_progress_bar=True)
    t_embed = time.perf_counter() - t0

    client = chromadb.PersistentClient(path=str(INDEX_DIR))
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    collection = client.create_collection(
        name,
        configuration={"hnsw": {"space": "cosine"}},
        metadata={"embedding_model": EMBEDDING_MODEL, "dimension": int(vectors.shape[1])},
    )
    collection.add(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=vectors.tolist(),
        documents=[c["text"] for c in chunks],
        metadatas=[{**{k: c[k] for k in METADATA_KEYS}, **x} for c, x in zip(chunks, extra)],
    )
    print(f"{collection.count()} chunks · dim {vectors.shape[1]} · device {device} · "
          f"model load {t_load:.1f}s · embed {t_embed:.1f}s → {INDEX_DIR} ('{name}')")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--enrich-v2", action="store_true", help=f"build {COLLECTION_V2} (exp-enrich-v2) instead")
    build_index(p.parse_args().enrich_v2)
