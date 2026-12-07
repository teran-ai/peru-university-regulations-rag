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
  `gemma4:26b`, temperature 0, seed 42, num_ctx 8192, think off. Prompt: playbook v1 + norm rules + narrow premise fix.
- **Decisions:** citation, scope, validity and note built from metadata; disclaimer appended by code; "not covered"
  phrase only when nothing is relevant, `Los documentos no cubren: …` for partial. RNGT 9/11 note made factual.
- **Problem → fix:** generation 50–70 s with embedder + reranker in fp32 on the GPU (5.1 GiB, spilled to shared
  memory) → fp16 + `empty_cache`: 2.1 GiB, 2.4–4.4 s, same top-5. Grouped "(A; B)" citations → match the core.
- **Smoke (6 q):** 2.6–4.6 s each; #3 says art. 17 is derogated; #6 "no cubren". Issues: #2 omits the NOTA;
  #5 retrieves only UTP chunks; the LLM alters citations ("— versión vigente"). 65 tests OK.

## 2026-12-07 · Phase 3: notes and exact citations by code

- **Built:** after generation, code rewrites citations the LLM altered ("— versión vigente", missing version) into
  the exact CITA, then appends "Nota (RNGT art. 11): …" for each cited chunk with a note, before the disclaimer.
  Only a suffix may follow the citation core, so "art. 17 y 18" is never cut to "art. 17". 73 tests OK.
- **Smoke:** #2 now shows the RNGT art. 11 note; no altered citations left. #3 wording changed between runs at
  temperature 0 (cites art. 17 only once) → Ollama output is not bit-stable; evaluate content, not exact text.
- **For the eval set:** hard question #5 (plagiarism in a registered thesis): RENATI art. 20 falls #4 → #6 with
  rerank, UTP wins on the literal word "plagio". Reranker unchanged until measured.
- **Eval criterion:** every claim carries a citation (in #1 two requirements of Ley art. 45 had none).
