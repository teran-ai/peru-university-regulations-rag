"""Project configuration: paths, models and chunking parameters."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"
INDEX_DIR = DATA_DIR / "index"

# Embeddings (Hugging Face name, never a local path). Also used to count tokens.
EMBEDDING_MODEL = "BAAI/bge-m3"
EMBEDDING_BATCH_SIZE = 16


def embedding_device() -> str:
    """'cuda' when a CUDA build of torch sees a GPU, otherwise 'cpu' (slower, same results).
    A function so that importing config does not import torch."""
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"

# Chroma
COLLECTION = "pe_regs"

# Chunking (tokens counted with the EMBEDDING_MODEL tokenizer)
MAX_TOKENS = 600   # an article above this is split by numeral
MIN_TOKENS = 40    # below this a chunk is reported as "very short" (not merged: one article = one chunk)
