# Project rules

- Repo language: English (code, docs, file names, commits). Evaluation questions and RAG answers: Spanish.
- 100% local: Ollama + local Hugging Face models. No external APIs.
- Never version `data/*.pdf`, `data/processed/` or `data/index/`. Sources and official links: `docs/sources.md`.
- Commits in English, one per change. Push only when asked.
- One experiment at a time, in its own collection or variant; the default does not change without approval.
  What is not adopted stays as a switched-off option and is logged.
- Before changing something, inspect and show the data.
- Log entries in `docs/log.md`: max 10 lines each.

## Commands (Git Bash, from the repo root)

```bash
.venv/Scripts/python -m ingest.chunker        # PDFs → data/processed/chunks.jsonl
.venv/Scripts/python -m ingest.index          # chunks → Chroma data/index/ (collection pe_regs, recreated)
.venv/Scripts/python -m scripts.report_chunks # counts, samples, anomalies, coverage, surviving junk
.venv/Scripts/python ask.py "pregunta"           # answer + sources + timings (needs Ollama)
.venv/Scripts/python -m pytest -q tests
```

Reindex order: `ingest.chunker` → `ingest.index`.
