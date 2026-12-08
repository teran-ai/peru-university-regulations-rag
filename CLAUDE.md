# Project rules

- Repo language: English for code, tests, file names, commits and `README.md`.
  Spanish for `README.es.md` (mirror of `README.md`, update both together), `docs/log.md`, `docs/sources.md`,
  `eval/README.md` and study notes in `docs/notes/` (the playbook and any notes we take). Evaluation questions and RAG answers: Spanish.
- 100% local: Ollama + local Hugging Face models. No external APIs.
- Never version `data/*.pdf`, `data/processed/` or `data/index/`. Sources and official links: `docs/sources.md`.
- Commits in English, one per change. Push only when asked.
- One experiment at a time, in its own collection or variant; the default does not change without approval.
  What is not adopted stays as a switched-off option and is logged.
- Before changing something, inspect and show the data.
- Log entries in `docs/log.md`: max 10 lines each, in Spanish.
- Every change to `docs/playbook.md` is mirrored in `docs/playbook.es.md` (Spanish translation), in the same commit.

## Commands (Git Bash, from the repo root)

```bash
.venv/Scripts/python -m ingest.chunker        # PDFs → data/processed/chunks.jsonl
.venv/Scripts/python -m ingest.index          # chunks → Chroma data/index/ (collection pe_regs, recreated)
.venv/Scripts/python -m scripts.report_chunks # counts, samples, anomalies, coverage, surviving junk
.venv/Scripts/python ask.py "pregunta"           # answer + sources + timings (needs Ollama)
.venv/Scripts/python -m scripts.show_source "RENATI art. 20"   # full chunk + metadata; --eval ID for an eval row
.venv/Scripts/python -m pytest -q tests
```

Reindex order: `ingest.chunker` → `ingest.index`.
