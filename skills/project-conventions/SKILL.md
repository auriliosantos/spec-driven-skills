---
name: project-conventions
description: "Read tech-stack.md, research official and community conventions for each language and framework (style, naming, folder structure, tooling, git workflow), and write project-conventions.md."
---

# Project conventions

Turn the agreed tech stack into one practical conventions document: how code is formatted, named, organized, tested and committed. Base it on each technology's official or community standards (PEP 8 for Python, for example), adapted to this project. The audience is both humans and coding agents, so rules must be concrete and checkable.

**Input:** `tech-stack.md` (argument or found next to the scope file). If it's missing, ask for the stack, or offer to run the tech stack skill first.

**Output:** `project-conventions.md` next to `tech-stack.md`.

## Core rules
- **Official sources first.** Language specs and style guides, framework docs, and the default config of the standard formatter or linter. Well-known community guides come next (for example Google's style guides, Airbnb's JavaScript guide). Use blogs only to break ties, and say so.
- **Research, don't recall.** Use web search to confirm current guidance and tool defaults; tools and recommendations change (for example Ruff now replacing flake8/isort/Black in many Python projects). Record each source with its link.
- **Enforce with tools.** Each formatting rule should map to a formatter or linter setting. A rule no tool can check goes in a short "review checklist".
- **Summarize, don't copy.** Write the rules in your own words and link to the source; don't paste sections of style guides.
- **Brownfield: document reality.** Existing code conventions win over the generic standard. Describe what's there and flag divergences; don't impose a reformat.

> **Asking questions:** where this file says AskUserQuestion, use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## Workflow

### 1. Read the inputs
- Read `tech-stack.md`. List every language, framework, database, infrastructure tool and client platform in it, with versions.
- Also read `agreed_terms.md` (for naming domain concepts in code) and `implementation-plan.md` / `openspec/` if present.
- **Detect the mode.** If source code already exists:
  - Read the config files: `.editorconfig`, `pyproject.toml`, `setup.cfg`, `.prettierrc`, `eslint` config, `tsconfig.json`, `.golangci.yml`, `rustfmt.toml`, `checkstyle.xml`, `.pre-commit-config.yaml`, CI workflows.
  - Sample about 5–10 representative files per language for indentation, quotes, naming, folder layout, test style and error handling.
  - Read `git log --oneline -30` for commit message style, and look at branch names.
  - Read an existing `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md` or style docs.
- **Git hosting (both modes).** Find the default branch (`git symbolic-ref refs/remotes/origin/HEAD`) and read `.github/` if present: PR templates, `CODEOWNERS`, workflows. If the GitHub CLI is installed and signed in, read (read-only) the repository's merge settings and branch protection: `gh repo view --json defaultBranchRef,squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed,deleteBranchOnMerge`, and `gh api repos/{owner}/{repo}/branches/<default>/protection` (a 404 means no protection).

### 2. Research each technology
For each language and framework, find and note (with sources):
- **Official style guide and the de facto formatter and linter.** Examples to adapt, not a fixed list:
  - Python: PEP 8, PEP 257 (docstrings), PEP 484 (typing); Ruff (lint + format) or Black; mypy or pyright
  - TypeScript / JavaScript: Prettier + ESLint (typescript-eslint); `strict` tsconfig
  - Java / Kotlin: Google Java Style or the Kotlin coding conventions; Checkstyle, Spotless, ktlint
  - Go: Effective Go, gofmt/goimports, golangci-lint
  - C#: .NET coding conventions, `dotnet format`, analyzers
  - Rust: rustfmt, clippy, API guidelines
  - SQL: naming and casing conventions for the chosen database, migration tool conventions
- **Framework conventions:** the recommended project structure and patterns (for example Django apps, FastAPI routers, Next.js app router, Spring Boot packages, Angular style guide), plus framework-specific dos and don'ts.
- **Version-specific points:** language features to prefer or avoid for the version in `tech-stack.md`.

If the community has competing standards (Black vs Ruff format, 88 vs 100 vs 120 columns, single vs double quotes, feature vs layer folders), collect them for step 3 instead of picking silently.

### 3. Settle the real choices
Use AskUserQuestion only for genuine choices, up to 4 per call, recommended option first with a one-line reason. Typical ones:
- Formatter and linter choice where there's more than one mainstream option
- Line length, quote style (only if the formatter leaves it open)
- Folder structure: by feature/module vs by layer
- Commit convention (for example Conventional Commits) and branching model (recommend short-lived feature branches off `main`, one OpenSpec change per branch and PR, over GitFlow, unless the project ships versioned releases that need release branches)
- Merge strategy. Recommend **squash**: one commit per change on `main`, reliable `git bisect`, and messy TDD history (red-test commits) never reaches `main`. Merge commits keep full history but add noise; rebase-and-merge keeps a linear history but only works with curated commits.
- Review and merge policy. Default: agents review with comment-only reviews (they share the author's GitHub account, and GitHub doesn't let authors approve their own PRs); a human gives the explicit go-ahead for every merge.
- Language for identifiers and comments (English vs Portuguese). Recommend English for code and the team's language for docs, but domain terms from `agreed_terms.md` must be consistent.

In brownfield, don't ask about things the codebase already settles; just document them.

### 4. Write `project-conventions.md`
Keep it scannable: short rules, examples where they help, no essays. Use this structure, and drop sections that don't apply:

```markdown
# Project Conventions — <Project>

> Based on tech-stack.md (<date>). Mode: greenfield | brownfield. Last updated <YYYY-MM-DD>.
> Rule of thumb: if a tool can enforce it, the tool is the source of truth.

## Quick reference
| Area | Convention | Enforced by |
|---|---|---|
| Python formatting | PEP 8, 4 spaces, 88 cols | Ruff format |
| ... | ... | ... |

## General (all languages)
- Encoding UTF-8, LF line endings, final newline, trim trailing whitespace (.editorconfig)
- Language for code identifiers / comments / docs
- Domain names come from agreed_terms.md (e.g. `Request`, not `Order`)

## <Language> (one section per language)
### Formatting
### Naming (modules, classes, functions, variables, constants, files)
### Imports and dependencies
### Types
### Docstrings and comments
### Error handling and logging
### Language features to prefer / avoid (for version X)

## <Framework> (one section per framework)
- Recommended patterns, anti-patterns, structure notes

## Folder structure
<tree of the agreed layout with one-line purpose per folder>

## Testing
- Framework, file and test naming, location, fixtures, what to test, coverage expectation

## Data and database
- Table and column naming, migrations workflow, no schema changes outside migrations

## Configuration and secrets
- Env vars / config files, no secrets in the repo, .env.example

## Git workflow
<!-- The implementation, review and ship skills read this section. Keep every key below. -->
- **Default branch:** `main` (protected; no direct commits)
- **Branches:** short-lived, created from up-to-date `origin/main`, one OpenSpec change per branch. Name: `<type>/<change-id>` with type `feat | fix | docs | refactor | chore | test`
- **Commits:** Conventional Commits, `<type>(<scope>): <description>`, mentioning the change-id in the body. Small and frequent; red-test commits are fine on feature branches because they're squashed on merge
- **Pull requests:** opened as **draft** at the start of the work, marked ready when done. Target size ≤ ~400 changed lines (larger means the change should be split). Body from `.github/pull_request_template.md`. CI must pass
- **Review:** agent reviews are comment-only (`gh pr review --comment`) with inline comments; findings are resolved by new commits on the branch, never by force-pushing reviewed commits away
- **Merge:** strategy `squash` | `merge` | `rebase`; squash title `<type>(<scope>): <description> (<change-id>)`; branch must be up to date with `main` (rebase, then `git push --force-with-lease`, only on the feature branch); delete the branch after merging
- **Merge approval:** a human gives the explicit go-ahead for every merge
- **Review reports:** `reviews/` holds local copies of agent review reports and is listed in `.gitignore`; the PR review is the record
- **Never:** force-push to `main`, commit secrets or `.env` files, merge with failing CI, rewrite history others have pulled

## Security and compliance
- Input validation, dependency scanning, logging without personal data (LGPD), etc.

## Tooling and enforcement
- Formatter / linter / type checker commands
- Pre-commit hooks and CI checks
- Config snippets (pyproject.toml, .editorconfig, eslint, etc.)

## Review checklist (what tools can't check)
- [ ] ...

## Divergences from the standard (brownfield)
| Area | Standard says | This codebase does | Decision |

## Sources
- [PEP 8 — Style Guide for Python Code](https://peps.python.org/pep-0008/) (accessed <date>)
- ...
```

### 5. Wire it in (offer, don't force)
- Offer to create or update the enforcement files from the snippets (`.editorconfig`, linter and formatter config, pre-commit, a CI lint step). In brownfield, only add what's missing; never change existing settings without the user's approval.
- Offer to set up the GitHub side of the Git workflow. In brownfield, only add what's missing:
  - `.github/pull_request_template.md` with: linked OpenSpec change, Why / What changes, scenario → test table, checklist (tests, lint, types, conventions, no secrets or personal data), review report link
  - `.github/CODEOWNERS`, if the user names owners
  - A CI workflow (`.github/workflows/ci.yml`) running the formatter check, linter, type checker and tests on pull requests
  - Repository merge settings and branch protection for `main`, through `gh api` (for example squash merge only, delete branch on merge, require pull requests and passing status checks, no force pushes). These change the repository's settings: show the exact settings and commands, and run them only after the user confirms. They need admin rights; if the call is refused, give the user the settings to apply on GitHub themselves. Don't require approving reviews unless a human reviewer other than the author exists.
- Offer to add a line to the agent instructions file (`CLAUDE.md`, `AGENTS.md` or `GEMINI.md`, whichever the project uses; create it if needed): `Follow project-conventions.md for code style, structure and git conventions.`
- Planning documents (`scope`, `agreed_terms.md`, `backlog.md`, `tech-stack.md`, `project-conventions.md`) go through the same workflow: offer to commit them on a `docs/<topic>` branch and open a PR for the user to merge.
- Add a dated entry to the scope's `## Decisions log` if a scope file exists.

### 6. Report
Finish briefly with: the main conventions per language in one line each, choices the user made, divergences found (brownfield), files created or offered, and sources consulted.

## Guardrails
- Don't present a rule as "the standard" without a source; label house choices as project decisions.
- Never recommend mass-reformatting an existing codebase as part of this skill. If the user wants it, suggest a separate, isolated change (and a `.git-blame-ignore-revs` entry).
- Keep the user's language for prose. Keep code examples, tool names and config keys as they are.
