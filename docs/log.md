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
