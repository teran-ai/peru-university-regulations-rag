<!--
Title: Conventional Commit naming the outcome, e.g. "fix(search): keep explicit article references when rewriting the query".
Keep the sections that carry information and delete the rest; never write "N/A".
Never paste text of the blind set (eval/questions-blind.csv or a later one) or of the regulations beyond short quotes.
-->

## Summary

<!-- 2–3 sentences: the problem, why it matters and what this PR does. Link the issue, log entry or ADR. -->

## Changes

<!-- Grouped by intent. Reviewer guide: where to start, what is generated (web/data/, eval/results/) or mechanical. -->

## Testing

<!-- Commands with their real results, e.g. `.venv/Scripts/python -m pytest -q tests` → N passed;
     `pnpm test`, `pnpm build` in web/. Manual steps someone can repeat. What was not tested. -->

## Evidence

<!-- Retrieval or generation change: before/after on the same set (✅ / ⚠️ / ❌, sources retrieved), number of runs,
     the adoption criterion fixed before the run, and the graded results file.
     Web change: before/after screenshots at 390 and 1280 px. -->

## Risk and rollback

<!-- What could break; whether it needs a reindex (ingest.chunker → ingest.index), a demo re-export
     (scripts.export_demo) or a redeploy; the flag that switches it off; how to revert. -->

## Out of scope

<!-- Deliberately left out, with the follow-up. -->
