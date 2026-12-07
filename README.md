# peru-university-regulations-rag
Local RAG over Peruvian university regulations (Ley 30220, SUNEDU, university rules) on degrees and diplomas — cites the norm and its version date. 100% local with Ollama.

Status: ingestion, chunking and index done (phases 0–2). No answer generation yet.

## Corpus

See [`docs/sources.md`](docs/sources.md) for the documents, their official links and whether each one is in force.
The PDFs are not versioned: download them into `data/` with the file names listed there.

## How to run

Requirements: Python 3.14. An NVIDIA GPU is optional.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

**torch: GPU or CPU.** `requirements.txt` pulls torch from PyPI, which on Windows is the CPU-only build
(`torch.__version__` ends in `+cpu`). That build works: the pipeline runs on CPU, just slower to embed.
For an NVIDIA GPU, replace it with the CUDA build from the PyTorch index. Pinning `torch==2.15.0` alone is
not enough, because pip treats the installed `+cpu` build as satisfying it:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

`config.embedding_device()` picks `cuda` when `torch.cuda.is_available()` and falls back to `cpu` otherwise;
no setting to change.

```bash
.venv/Scripts/python -m ingest.chunker         # PDFs → data/processed/chunks.jsonl
.venv/Scripts/python -m ingest.index           # embeddings (BAAI/bge-m3) → Chroma in data/index/
.venv/Scripts/python -m scripts.report_chunks  # ingestion report
```

If the `BAAI/bge-m3` download hangs, set `HF_HUB_DISABLE_XET=1` (the scripts set it by default).
