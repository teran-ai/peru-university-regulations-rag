# peru-university-regulations-rag

[Versión en español](README.es.md)

Local RAG over Peruvian university regulations on academic degrees and professional titles (Ley 30220, SUNEDU
regulations, a university's own rules). It answers in Spanish, cites the norm and its version date, flags
derogated provisions and never presents a single university's rule as a general one. 100% local with Ollama:
no external APIs.

**[Live demo](https://rag-normativa-universitaria.vercel.app)** · [How it works](#how-it-works) ·
[Evaluation](#evaluation) · [Installation](#installation) · [Usage](#usage) · [Website](#website) · [Limits](#limits) ·
[Next steps](#known-limitations--next-steps)

[![Home page of the demo site](docs/img/web-home.png)](https://rag-normativa-universitaria.vercel.app)

**Results so far**, graded by hand: 34 of 45 development questions correct, and 13 of 15 on a blind set run once.
Details and caveats in [Evaluation](#evaluation).

## How it works

```
PDFs ──► one chunk per article ──► bge-m3 embeddings ──► Chroma
                                                           │
question ──► bge-m3 top-50 ──► bge-reranker-v2-m3 top-8 ◄──┘
                                       │
                                       ▼
                         gemma4:26b (Ollama, temperature 0)
                                       │
                                       ▼
        code: exact citations + notes of cited chunks + fixed disclaimer
```

- **Chunks:** one article or disposition per chunk (split by numeral above 600 tokens), with metadata for
  document, article, version date, whether it is in force and a note (for example, which norm derogated it).
- **Retrieval:** 50 candidates by embeddings, reordered by the reranker; the top 8 hold at most 4 chunks of one
  document (`MAX_PER_DOC` in `config.py`), so a question about the law is not answered only from one
  university's rules. Up to 2 more chunks that the cap left out are added at the end (`EXTRA_CAP`).
- **Prompt:** the model only sees those 8 to 10 chunks. Each chunk comes with its citation, its scope
  (law/SUNEDU vs university-only), its validity and its note.
- **After generation:** code rewrites any citation the model altered into the exact one, appends the notes of
  the cited chunks and the disclaimer, so these parts never depend on the model. If the question asks for names
  ("which universities…?") and the answer gives none, code can answer "not covered" (`NAMES_GUARD`, off by default
  since the blind run: it deleted a correct answer).

## Example

```text
$ .venv/Scripts/python ask.py "¿En cuánto tiempo debe la universidad pedir a SUNEDU la inscripción de un grado después de expedir el diploma?"

El Secretario General o quien haga sus veces de las universidades, instituciones y escuelas de educación
superior, debe presentar ante la Dirección de Documentación e Información Universitaria y Registro de Grados y
Títulos, la solicitud de inscripción del grado o título según corresponda, dentro de los treinta (30) días
hábiles siguientes a la fecha de la expedición del diploma, bajo responsabilidad (RNGT art. 11, modificado por
RCD 0003-2026).

Nota (RNGT art. 11): La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde el
17/01/2026 (RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está vigente.

Información referencial basada en normas públicas; verifica el texto oficial vigente.

Coverage: full

Retrieved sources (rerank score):
  [A] rcd0003-0011     0.997  in force     cited  (RNGT art. 11, modificado por RCD 0003-2026)
  [B] rcd0003-0010     0.997  in force     -      (RNGT art. 9, modificado por RCD 0003-2026)
  [C] rcd0003-0012     0.937  in force     -      (RNGT art. 12, modificado por RCD 0003-2026)
  [D] renati-0033      0.723  in force     -      (Reglamento RENATI, art. 22 — texto integrado 03/2023)
  [E] rcd0003-0001     0.682  in force     -      (RCD 0003-2026, considerandos)
  [F] renati-0031      0.517  in force     -      (Reglamento RENATI, art. 20 — texto integrado 03/2023)
  [G] renati-0018      0.499  in force     -      (Reglamento RENATI, art. 8 — texto integrado 03/2023)
  [H] renati-0032      0.432  in force     -      (Reglamento RENATI, art. 21 — texto integrado 03/2023)

Times: search 0.70s · generation 3.86s · total 4.56s · prompt 4078 tokens
```

## Evaluation

Every answer is graded by hand against the text of the regulations; automatic checks (sources retrieved and cited,
required terms) only guide the review. Results of the current default configuration:

| Set | Questions | Correct | Partial | Wrong |
|---|---:|---:|---:|---:|
| Development, v1 (used to tune the system) | 18 | 15 | 2 | 1 |
| Development, v2 (not seen before the set was frozen) | 27 | 19 | 6 | 2 |
| **Development, total** | **45** | **34** | **8** | **3** |
| **Blind set, one run** | **15** | **13** | **1** | **1** |
| Blind set, without the 6 questions similar to other sets | 9 | 7 | 1 | 1 |

- **Read the development figure with care:** some settings were chosen by looking at those same questions, so expect
  somewhat worse results on new ones. The blind set is small and already used up: it cannot confirm future changes.
- **Retrieval:** 48 of the 59 expected sources of the development set reach the model.
- **Adopted after measuring:** the reranker, the cap per document, top-8 instead of top-5 and the extra chunks.
- **Tested and not kept:** query rewriting, extra prompt rules, a looser cap, contextual enrichment of the chunks (none
  of its modes beat the baseline) and the names guard. Query rewriting, the rules, enrichment v2 and the guard remain
  as switched-off options.

What I discarded and why, in a short [LinkedIn post](https://www.linkedin.com/feed/update/urn:li:activity:7538257088913764352/) (in Spanish):

<a href="https://www.linkedin.com/feed/update/urn:li:activity:7538257088913764352/"><img src="docs/img/linkedin-post.png" alt="LinkedIn post image: what I learned from what I discarded. 13 of 15 correct on the blind set, 34 of 45 on the development set; reranker and cap per document kept; query rewriting discarded." width="360"></a>

The questions and grading rules are in [`eval/README.md`](eval/README.md), every experiment with its before and after
in [`eval/experiments.csv`](eval/experiments.csv), and the graded runs in `eval/results/`. To run the evaluation:

```bash
.venv/Scripts/python -m eval.run --rerank on --label my-run                    # answers + automatic checks (needs Ollama)
.venv/Scripts/python -m eval.run --rerank on --retrieval-only --label my-run   # search only, no LLM
```

Both write an `.xlsx` to `eval/results/`; the first one has an empty `verdict` column for the manual grade.
The `.xlsx` are versioned: they are the evidence of the manual grade, with the full answers.
`.venv/Scripts/python -m eval.export_verdicts` copies the grades of every run (id, run, verdict, comment,
checks_failed) to [`eval/results/verdicts.csv`](eval/results/verdicts.csv), a summary without answers or regulation
text. `scripts/export_demo.py` reads the grades from the `.xlsx` (not from the CSV): a question of the demo inherits a
grade only if its answer is identical to the graded one.

## Installation

Requirements: Python 3.14 and [Ollama](https://ollama.com) 0.40 or later. An NVIDIA GPU is optional.
The commands use Git Bash on Windows; on Linux or macOS, replace `.venv/Scripts/python` with `.venv/bin/python`.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
ollama pull gemma4:26b          # ~18 GB
```

**torch: GPU or CPU.** `requirements.txt` pulls torch from PyPI, which on Windows is the CPU-only build
(`torch.__version__` ends in `+cpu`). That build works: everything runs on CPU, embeddings are just slower.
For an NVIDIA GPU, replace it with the CUDA build from the PyTorch index. Pinning `torch==2.15.0` alone is not
enough, because pip treats the installed `+cpu` build as satisfying it:

```bash
.venv/Scripts/python -m pip install "torch==2.15.0+cu134" --index-url https://download.pytorch.org/whl/cu134
.venv/Scripts/python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # 2.15.0+cu134 True
```

`config.embedding_device()` picks `cuda` when available and falls back to `cpu`; there is no setting to change.
On a GPU the embedder and reranker load in fp16 so they fit next to the LLM (in fp32, Windows spilled to shared
memory and each answer took ~60 s instead of ~3 s).

If the `BAAI/bge-m3` download hangs, set `HF_HUB_DISABLE_XET=1` (`ingest.chunker`, `ingest.index` and
`rag/search.py` already set it by default).

## Usage

1. **Corpus.** [`docs/sources.md`](docs/sources.md) lists the documents, their official links and whether each
   one is in force. The PDFs are not versioned: download them into `data/` and check their sha256 with

   ```bash
   .venv/Scripts/python -m scripts.fetch_sources   # official PDFs → data/, sha256 checked
   ```

   The RCD 0003-2026 is the only one made by hand (El Peruano serves it as a web page): the script says how.
2. **Build the index:**

   ```bash
   .venv/Scripts/python -m ingest.chunker         # PDFs → data/processed/chunks.jsonl
   .venv/Scripts/python -m ingest.index           # embeddings (BAAI/bge-m3) → Chroma in data/index/
   .venv/Scripts/python -m scripts.report_chunks  # ingestion report: counts, samples, anomalies, junk
   ```

3. **Ask:**

   ```bash
   .venv/Scripts/python ask.py "¿Qué requisitos pide la Ley 30220 para obtener el grado de bachiller?"
   .venv/Scripts/python ask.py --no-rerank "..."   # embeddings only, without the reranker
   ```

4. **Check a source by hand** (full chunk text and metadata, no models needed):

   ```bash
   .venv/Scripts/python -m scripts.show_source "RENATI art. 20" "RNGT art. 17; RNGT art. 17-A"
   .venv/Scripts/python -m scripts.show_source --eval 6   # expected_sources of row 6 of eval/questions.csv
   ```

5. **Tests:** `.venv/Scripts/python -m pytest -q tests` (no Ollama or GPU needed).

## Website

The [demo](https://rag-normativa-universitaria.vercel.app) is a static Next.js site in [`web/`](web/). It shows the 45
development questions with the answer, its citations, the retrieved chunks and the manual grade, plus the evaluation,
every experiment and the pipeline. **The answers are pregenerated by this system running locally**: the site calls no
model and has no backend, so visitors cannot ask their own questions.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

It builds from the versioned JSON in `web/data/`, without Python, models or Ollama. After changing the default
configuration, export the data again from the repo root:

```bash
.venv/Scripts/python -m scripts.export_demo           # answers the 45 questions (needs Ollama and the index)
.venv/Scripts/python -m scripts.export_demo --check   # only validates web/data/
```

Pages, architecture, data contract and deployment: [`web/README.md`](web/README.md). Why it is static:
[ADR 0001](docs/adr/0001-static-demo-with-pregenerated-answers.md).

## Project structure

```
ask.py        command-line questions
config.py     paths, models and every retrieval and generation setting
ingest/       PDFs → chunks → Chroma index
rag/          search, answer generation, exact citations
prompts/      prompts in Spanish
eval/         question sets, automatic checks, graded runs, experiments
scripts/      reports, source viewer, export of the demo data
tests/        pytest suite
web/          static demo site (Next.js)
docs/         sources, log, playbook, decisions (ADR)
```

## Limits

- **Small corpus:** 4 documents (Ley 30220, Reglamento RENATI, RCD 0003-2026-SUNEDU-CD and the UTP Reglamento
  de Grados y Títulos v13). Other universities' rules are not covered.
- **Known weak spot:** questions that need several documents: 4 of 9 correct in the development set, the other 5
  partial.
- **Not legal advice:** answers are for reference only; always check the official text in force.

## Known limitations / next steps

The project is closed at the figures above. These are the known gaps and what would come next:

- **Vocabulary mismatch (blind #204, wrong):** "¿Cuántos años puedo parar por chamba?" never reaches Ley 30220
  art. 100, which speaks of "reserva de matrícula" for work reasons: that article is not among the 10 chunks the
  model sees, and it answers "not covered". Query rewriting did not help on the development set; a glossary of colloquial terms or hybrid search (BM25 +
  embeddings) are the next things to try.
- **Incomplete answer (blind #208, partial):** it gives the 24-month embargo but omits that only the metadata is
  visible meanwhile, which is in RENATI art. 12. Same weak spot as the multi-document questions.
- **English headings in the RNGT chunks:** the header embedded in the text of the RCD 0003-2026 chunks reads
  "RNGT art. 11 (amended by RCD 0003-2026 art. 1)". It should be in Spanish like the rest; the fix needs a reindex and
  a new evaluation run, so it was not made after the blind run.
- **UTP v05 not included:** the official link now serves v13 and the real v05 was not found, so the corpus has no
  derogated university version to test against.
- **A new blind set before any further tuning:** the current one is used up. The next one should be written by an
  isolated session and kept outside git, so the public repo cannot leak it.
- **RCD 0003-2026 is downloaded by hand:** El Peruano's PDF is a 4-page newspaper layout that the chunker does not
  parse, so the document is the web page printed to PDF from Chrome; `scripts.fetch_sources` explains how.
- **`scripts.export_demo` needs the `.xlsx` of the graded runs:** it inherits grades by comparing the answer text,
  which `verdicts.csv` does not keep. The `.xlsx` are versioned, but the export fails if they are missing.

## Documentation

- [`docs/playbook.md`](docs/playbook.md): how this RAG was built, phase by phase, with the working prompts.
- [`docs/sources.md`](docs/sources.md): corpus, official links and validity (Spanish).
- [`docs/log.md`](docs/log.md): decisions, problems and figures (Spanish); [`docs/bitacora.md`](docs/bitacora.md) is the
  day-by-day summary.
- [`docs/notes/playbook.md`](docs/notes/playbook.md): study notes on the concepts (Spanish).
- [`docs/adr/`](docs/adr/): architecture decisions.

## License

Code under the [MIT License](LICENSE). The regulations belong to their issuers and are not covered by the MIT License
([`NOTICE`](NOTICE)).
The repo quotes fragments of them for evaluation purposes, each with its source ([`docs/sources.md`](docs/sources.md)):
the PDFs are not versioned, and the site shows only excerpts of the UTP rules, which forbid reproduction.
