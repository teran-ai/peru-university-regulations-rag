# Log

## 2026-12-07 · Phases 0–2: environment, ingestion + chunking, index

- **Goal:** clean article-level chunks from the 4 available PDFs and a local vector index. No answer generation.
- **Environment:** Python 3.14.6 venv, torch 2.15.0+cu134 (PyPI gave `+cpu` again), RTX 5090, pdfplumber (MIT,
  chosen over PyMuPDF/AGPL for a public repo), bge-m3 + Chroma reused from the playbook; tokens counted with the
  bge-m3 tokenizer.
- **Decisions:** two-column pages (Ley, RENATI) read column by column, with centred titles as full-width bands;
  derogated provisions kept as short `in_force=false` chunks with the derogating norm in `note`; RCD 0003-2026
  splits into its own articles + the RNGT articles it amends/incorporates.
- **Problem → fix:** UTP "v05" download is a copy of v13 (identical text) → pending, not ingested.
  8 Ley articles open with “ → regex accepts it. Chapter-name notes were loose chunks → attached to the chapter's
  first article. Line-final hyphens: "009- 2015" → kept without space; "autode- terminativa" → rejoined only
  when the fragment is never a standalone word in the document (keeps "económico-financiera").
- **Numbers:** 331 chunks (Ley 177, RENATI 53, RCD 20, UTP v13 81) · 11 not in force · coverage 100 %
  (Ley 138 incl. 5 "-A/-B/-C", RENATI 30, UTP 69, RCD 15) · junk hits 0 · 1 chunk > 600 tok (753, one long paragraph) · 41 tests OK · index 4 s on GPU (CPU fallback in `config.embedding_device()`).
- **Pending:** real UTP v05; evaluation set (questions + verified quotes) before tuning retrieval.

## 2026-12-07 · Phase 3: answer generation (CLI)

- **Built:** `rag/search.py` (bge-m3 top-50 → bge-reranker-v2-m3 top-5, `--no-rerank`), `rag/answer.py`, `ask.py`;
  `gemma4:26b` in Ollama, temperature 0, seed 42, num_ctx 8192, think off. Prompt = playbook v1 base + norm rules
  (hierarchy law/SUNEDU vs UTP, derogated, notes) + narrow premise correction from v5 (no "related info" clause).
- **Decisions:** citations, scope, validity and note built by code from metadata and copied by the LLM; disclaimer
  appended by code; "not covered" phrase only when nothing is relevant, `Los documentos no cubren: …` for partial.
  RNGT 9/11 note made factual (date resolved, "already in force"); reindexed.
- **Problem → fix:** generation 50–70 s with embedder + reranker in fp32 on the GPU (5.1 GiB, Windows spilled to shared memory) →
  fp16 + `empty_cache` after search: 2.1 GiB, 2.4–4.4 s, same top-5 on the 6 smoke questions.
  Cited-source detection missed grouped "(A; B)" and invented suffixes → match the citation core.
- **Smoke (6 q, not the eval set):** 6/6 answered in 2.6–4.6 s; #3 says art. 17 is derogated; #6 "no cubren".
  Issues: #2 omits the NOTA of RNGT art. 11; #5 retrieves only UTP chunks (reranker moves RENATI art. 20 from #4 to #6);
  LLM sometimes alters citations ("— versión vigente"). 65 tests OK.
