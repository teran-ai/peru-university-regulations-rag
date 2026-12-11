# web/ — static public demo of the RAG

Next.js (App Router) + React + TypeScript (strict) + Tailwind, built with `output: 'export'`: `pnpm build` writes a
static site to `out/`, deployed on Vercel with Root Directory = `web`. No server at runtime.
Why static and where the data comes from: @../docs/adr/0001-static-demo-with-pregenerated-answers.md
Adapted by hand from the kit's Next.js template (its server-side rules do not apply here).

## Commands (from web/)
- `pnpm dev` · `pnpm build` (also validates every JSON in `data/`) · `pnpm preview` (serves `out/`)
- `pnpm typecheck` · `pnpm lint` · `pnpm test` (Vitest; `pnpm test -- src/path/file.test.ts` for one file)
- Data: `.venv/Scripts/python -m scripts.export_demo` from the repo root. Never edit `data/*.json` by hand.

## Architecture (feature-based)
- `src/app/` — routes only: thin pages that load data and render a feature. Spanish route names (`explorador`, …).
- `src/features/<feature>/` — `components/` and `index.ts` (public API). Features: `questions`, `evaluation`,
  `pipeline`, `overview`.
- `src/shared/` — `data/` (zod schemas + loaders of `data/*.json`, the only code that reads them), `ui/` (design
  system), `lib/` (pure helpers), `config/` (site links).
- Dependency rule: `app → features → shared`. A feature never imports another feature's internals; `shared/` never
  imports from `features/`.

## Static export rules (non-negotiable)
- Data is read at build time in Server Components through `@/shared/data`. No `fetch`, no API routes, no server
  actions, no cookies/headers, no middleware/proxy, no ISR.
- Dynamic routes export `generateStaticParams` and `dynamicParams = false`.
- `next/image` is unoptimized; prefer inline SVG for diagrams.
- Client components (`'use client'`) only for interaction (search and filters), at the smallest leaf, and they get
  only the light data they need: never pass every chunk text to the client.

## Conventions
- All user-facing text in Spanish. Code, comments and commits in English.
- Design tokens only (`src/app/globals.css` `@theme`): no hard-coded colors.
- Accessibility: semantic HTML, visible focus, keyboard navigation, AA contrast, status never by color alone.
- Never publish anything from the blind or names sets: `tests/test_export_demo.py` checks `data/`.

## Definition of done
`pnpm typecheck`, `pnpm lint`, `pnpm test` and `pnpm build` pass; pages checked at 390px and 1280px.
