# Static demo

Public demo of the RAG: pregenerated answers, citations, retrieved chunks and the evaluation. See the repo
[README](../README.md#live-demo) and [`CLAUDE.md`](CLAUDE.md).

```bash
pnpm install
pnpm dev       # http://localhost:3000
pnpm build     # static site in out/
```

The data in `data/` comes from `python -m scripts.export_demo` (repo root, needs Ollama).
