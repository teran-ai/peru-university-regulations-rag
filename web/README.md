# Demo site

[Versión en español](README.es.md) · [Project README](../README.md)

Public site of the [Peruvian university regulations RAG](../README.md): the evaluation questions with the system's
answers, their citations, the retrieved chunks and the manual grade. The site itself is in Spanish.

**<https://rag-normativa-universitaria.vercel.app>**

[![Question detail: answer with its citation, manual grade and sources](../docs/img/web-question.png)](https://rag-normativa-universitaria.vercel.app/explorador/30/)

The site is fully static. The answers were generated beforehand by the RAG running locally: nothing here calls a model,
and there is no backend, database or environment variable. The reasons are in
[ADR 0001](../docs/adr/0001-static-demo-with-pregenerated-answers.md).

## Pages

| Route               | Content                                                                                              |
| ------------------- | ---------------------------------------------------------------------------------------------------- |
| `/`                 | Key figures, the vocabulary problem the RAG solves, the stack and the corpus with its official links |
| `/explorador/`      | The 45 questions, with search and filters by type, cited norm and grade                              |
| `/explorador/[id]/` | One question: answer with linked citations, ranked chunks, checks and expected answer                |
| `/evaluacion/`      | Methodology, results and every experiment, including the rejected ones                               |
| `/como-funciona/`   | The pipeline, from the PDFs to the answer                                                            |

## Quick start

Requirements: Node.js 24.15 or later (or 22.22.2 or later within 22) and pnpm 11. Python, Ollama and a GPU are not
needed. The build downloads the typefaces from Google Fonts, so it needs an internet connection.

```bash
cd web
pnpm install
pnpm dev          # http://localhost:3000
```

| Command          | What it does                                                       |
| ---------------- | ------------------------------------------------------------------ |
| `pnpm dev`       | Development server                                                 |
| `pnpm build`     | Validates `data/` and writes the static site to `out/`             |
| `pnpm preview`   | Serves `out/` locally (run `pnpm build` first)                     |
| `pnpm typecheck` | Generates the route types and runs TypeScript                      |
| `pnpm lint`      | ESLint                                                             |
| `pnpm test`      | Vitest; for a single file: `pnpm test src/shared/lib/text.test.ts` |
| `pnpm format`    | Prettier                                                           |

## Stack

Next.js 16 (App Router, `output: 'export'`), React 19, TypeScript, Tailwind CSS 4, Zod 4, Vitest and Testing Library.

## Data

```
local RAG ──► scripts/export_demo.py ──► web/data/*.json ──► Zod validation ──► static pages
(Ollama)      (repo root)                (versioned)         (at build time)    (out/)
```

| File               | Content                                                            |
| ------------------ | ------------------------------------------------------------------ |
| `meta.json`        | Date, commit, models and configuration of the export; corpus       |
| `questions.json`   | Questions, answers, citations, retrieved chunks, checks and grades |
| `chunks.json`      | Text and metadata of the chunks the questions use                  |
| `evaluation.json`  | Results by set and by type                                         |
| `experiments.json` | Experiments with their before, after and decision                  |

**Never edit these files by hand.** Regenerate them from the repo root, with Ollama running and the index built:

```bash
.venv/Scripts/python -m scripts.export_demo           # answers the 45 questions, one at a time
.venv/Scripts/python -m scripts.export_demo --check   # only validates web/data/, without Ollama
```

- **Contract:** `src/shared/data/schema.ts` mirrors what the exporter writes; change both together. If a file breaks the
  contract or the files do not agree with each other, the build fails.
- **Grades:** an answer keeps its manual grade only if it is identical to the one that was graded; otherwise it is shown
  as pending.
- **Never published:** the questions of the blind and names sets (`tests/test_export_demo.py` checks it). Only excerpts of
  the UTP rules are shown, because they forbid reproduction.

## Share image and icons

`src/app/opengraph-image.png`, `apple-icon.png` and `favicon.ico` are generated files. After changing the title, the fonts
or the corpus, render them again (needs Google Chrome and a connection for the web fonts):

```bash
node scripts/brand-images.mjs
```

`brand/` holds the TERÁN logo files, copied as-is from the portfolio.

## Architecture

```
src/
├── app/          routes: thin pages that load the data and render a feature
├── features/     overview · questions · evaluation · pipeline
└── shared/
    ├── data/     Zod schemas and loader; the only code that reads data/*.json
    ├── ui/       design system: navigation, footer, theme, cards, badges
    ├── lib/      pure helpers
    └── config/   site name, links and navigation
```

- **Dependencies:** `app → features → shared`. A feature is imported only through its `index.ts`.
- **Server Components by default:** the data is read at build time. Client components are only for interaction and get
  just the data they need.
- **Design:** colors are tokens in `src/app/globals.css`. Dark is the default theme; if the visitor picks light, the
  choice is saved in their browser.
- **Accessibility:** AA contrast, keyboard navigation, and no status shown by color alone.
- **Language:** the site's text is in Spanish; the code, in English.

The full rules for contributing are in [`CLAUDE.md`](CLAUDE.md).

## Deployment

The site runs on Vercel with **Root Directory = `web`** and no environment variables. Since `out/` is static HTML, CSS and
JavaScript, it also works on any static host that serves it from the root of a domain.

The GitHub link in the footer is hidden while the repo is private; `repoPublic` in `src/shared/config/site.ts` turns it
on.

Before publishing a change, `pnpm typecheck`, `pnpm lint`, `pnpm test` and `pnpm build` must pass, and the pages are
checked at 390 px and 1280 px wide.

## License

Code under the [MIT License](../LICENSE). The regulation texts in `data/` belong to their issuers and are not covered by
the MIT License ([`NOTICE`](../NOTICE)): they are fragments quoted for evaluation purposes, each with its source.
