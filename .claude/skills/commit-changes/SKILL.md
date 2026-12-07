---
name: commit-changes
description: Reviews the pending changes, splits them into categorized Conventional Commits (feat, fix, refactor, chore...) with descriptive messages, and hands the push command to the user. Never pushes. Use when the user asks to commit, save or "subir" their changes.
argument-hint: "[optional: what to include or leave out]"
---

# Categorized commits

Works for any stack: the check commands and architecture rules come from the project's `CLAUDE.md`.

## 0. Look at the state
- `git status --short`, `git branch --show-current`, `git log --oneline -5` (or note that the repo has no commits yet) and `git remote -v`.
- Nothing to commit → say so and stop. If $ARGUMENTS limits what to include, respect it.

## 1. Check before committing
- Run the checks listed in `CLAUDE.md` ("Commands" / "Definition of done"): format check, lint or static analysis, typecheck or compile.
- Tests: only the ones related to the changed files (for example `vitest related --run <files>`, `jest --findRelatedTests <files>`, `flutter test <test files>`, a filtered Gradle task). The full suite only if the change touches test config, shared setup or infrastructure used by most of the project.
- A build only if the change touches routing, build config or dependencies.
- Check that the changes respect the architecture rules in `CLAUDE.md` (layers, public APIs, dependency direction).
- If anything fails, show it and ask whether to fix it first. Do not commit known failures silently.

## 2. Group the changes
- Read the diffs (`git diff`, `git diff --cached`, and the content of untracked files) and group them by **functional change**, whether there is 1 file or 100.
- One commit = one reason to change. Order the commits so each one compiles on its own (models before the code that uses them).
- If one file mixes two changes, split it by hunks: write the partial patch to a temp file and stage it with `git apply --cached <patch>`.
- Lockfiles go with the dependency change that caused them. Generated files (`*.g.dart`, `*.freezed.dart`, l10n output...) go with their source change.
- **Never stage**: `.env*` (except `.env.example`), `.claude/settings.local.json`, `CLAUDE.local.md`, signing keys (`*.jks`, `*.keystore`, `key.properties`), `local.properties`, credentials. If one of them is not ignored, warn the user and propose the `.gitignore` line.

## 3. Type and message
Choose the type by the value the change brings:

| Type | When |
|---|---|
| `feat` | new behavior the user can see or use |
| `fix` | corrects a bug |
| `refactor` | changes structure without changing behavior |
| `perf` | improves performance |
| `test` | only adds or fixes tests |
| `docs` | only documentation (README, `docs/`, `CLAUDE.md`, ADRs) |
| `style` | formatting only, no logic |
| `build` | dependencies, build tools, bundler/Gradle/pubspec config |
| `ci` | pipelines and CI config |
| `chore` | tooling and setup that is none of the above (Claude Code config, editor files, scaffolding) |
| `revert` | reverts an earlier commit |

Message in English, Conventional Commits:
```
<type>(<scope>): <what it brings, imperative, lowercase, no period>

- <relevant change and why>
```
- `scope` = the feature (`auth`, `orders`), or `ui`, `core`, `config`, `deps`, `docs`, `l10n`. Omit it if the commit spans the whole project.
- Breaking change: `<type>(<scope>)!:` plus a `BREAKING CHANGE:` line in the body.
- Leave out the body only when the subject says everything.
- **Never** add `Co-Authored-By`, "Generated with Claude Code" or any other attribution.
- Multi-line messages: write the message to a temp file and run `git commit -F <file>`. That works the same in Bash and PowerShell.

## 4. Commit, never push
- Before the first commit, show the plan: the list of commits (type, scope, subject and files). Then make them in order.
- Never `git push`, never `--amend` on commits that are not yours from this session, never `--no-verify`. If a pre-commit hook fails, fix the cause and create the commit again.
- At the end, show `git log --oneline` for the new commits, a summary of the checks, and the exact push command for the user to run with the `!` prefix:
  - Branch with upstream: `! git push`
  - New branch or no upstream: `! git push -u origin <branch>`
  - No remote: first `! git remote add origin <url>` (or `! gh repo create`)
  - Never suggest `--force` or `--no-verify`.
