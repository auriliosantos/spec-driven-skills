---
name: implement-tdd-openspec
description: "Implement an OpenSpec change with strict red-green-refactor TDD on its own git branch, following project-conventions.md and tech-stack.md, get it adversarially reviewed, and hand it off as a pull request ready to merge."
---

# Implement an OpenSpec change with TDD

Take one OpenSpec change and implement it test-first, in red → green → refactor cycles. The result is maintainable code that does what the spec says, no more and no less, following `project-conventions.md` and `tech-stack.md`.

The work happens on its own branch, created from `main`, and ends as a **pull request**. The `adversarial-review` skill reviews the PR; the `ship-change` skill archives the change and merges it, only after the user's explicit go-ahead.

**Argument:** a change-id, or a PR number or branch to **resume** (for example to fix review findings). If none is given, take the first change with status `proposed` in `implementation-plan.md` whose dependencies are done, and confirm it with the user. Otherwise, list `openspec list` and ask.

## Core rules
- **No production code without a failing test that needs it.** The only exceptions are pure scaffolding and config (project setup, build files, migrations needed for a test to run); note those in the commit.
- **Never weaken a test to make it pass.** Don't delete it, skip it, loosen its assertion, or edit its expected value during the green step. If a test is wrong, stop, explain why, and fix it as its own step.
- **The spec is the contract.** Implement what the scenarios require (YAGNI). If the spec is ambiguous, contradictory or wrong, stop and ask. With the user's approval, update the proposal's deltas first, then the code. Never drift silently.
- **Stay inside the change.** No unrelated refactors, fixes or upgrades. Note them under Follow-ups instead.
- **Never touch `main` directly.** All work goes to the change's branch. This skill never merges, approves or archives; that's `ship-change`, after the user says so.

> **Asking questions:** use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## 1. Prepare
- Read the change: `proposal.md`, `tasks.md`, `design.md` (if present), and every spec delta under `openspec/changes/<id>/specs/`.
- Read `project-conventions.md`, `tech-stack.md`, `agreed_terms.md`, and `openspec/AGENTS.md` if present. The project's OpenSpec instructions win over this file for OpenSpec commands and formats.
- Run `openspec validate <id> --strict` (if the CLI exists). Fix format problems only; anything that changes meaning needs the user's approval.
- Check dependencies: every change listed in "Depends on" must already be merged into `main` (archived). If one is still in an open PR, stop and say which. Recommend shipping it first: branching on top of an unmerged branch causes conflicts once that branch is squash-merged.
- **Git and GitHub setup** (follow the "Git workflow" section of `project-conventions.md`; the defaults below apply when it's silent):
  - The working tree must be clean; if it isn't, ask how to proceed. Don't stash or discard the user's changes on your own.
  - Check `gh auth status`. If the GitHub CLI isn't available or signed in, continue with plain git, and at the points below give the user the link to do the GitHub step themselves.
  - `git fetch origin`.
  - **Resume or start?** If a branch for this change already exists (locally or on `origin`) or an open PR does (`gh pr list --head <branch>`), this is a **resume**: switch to it, `git pull --ff-only`, and read the latest report in `reviews/` and the PR's review comments (`gh pr view <n> --comments`). Go to step 5.1 to work on the findings.
  - Otherwise create the branch from fresh `main`: `git switch -c <type>/<change-id> origin/main`, with the type and name format from the conventions (for example `feat/add-appointment-booking`).
  - Commits are required (the PR is built from them). Stage files explicitly; never commit `reviews/` (local review copies), secrets or `.env` files. Ask once whether to commit after each cycle or after each task. Use the commit format from the conventions, and mention the change-id in the body.
- **Baseline:** run the full test suite, linter, formatter check and type checker. Record any pre-existing failures. Don't fix them, and don't let them hide new failures.
- **Open a draft PR early**, right after the first commit, so CI runs from the start:
  - `git push -u origin <branch>`
  - `gh pr create --draft --base main --title "<type>(<scope>): <description> (<change-id>)" --body-file <file>`, with a body that follows `.github/pull_request_template.md` if it exists. Otherwise include: a link to `openspec/changes/<change-id>/`, Why / What changes (from `proposal.md`), the scenario → test table (filled in as you go), and a checklist.
  - Without `gh`, push the branch and give the user the compare link (`https://github.com/<owner>/<repo>/compare/main...<branch>?expand=1`).

## 2. Map scenarios to tests
Build a traceability list before writing any code:

| Requirement | Scenario | Test level | Test name / file | Status |
|---|---|---|---|---|

- Every `#### Scenario:` gets at least one test. Name tests so the scenario is recognizable (following the naming convention), for example `test_rejects_request_without_approver`.
- Choose the level per the testing section of the conventions:
  - unit tests for domain logic
  - integration tests for database, API and external boundaries
  - a few end-to-end tests for the main user flow
- Add edge cases the scenario implies (empty input, limits, permissions), but don't invent new behavior.
- **Brownfield:** for each piece of existing code you'll modify that lacks tests, plan **characterization tests** first. They pin down current behavior and must pass before you change anything.
- Order the work following `tasks.md`, and within each task go scenario by scenario, simplest first.

Show the list briefly, then start.

## 3. Red → green → refactor (repeat per test)

**RED**
1. Write **one** test for the next behavior, in the project's test style.
2. Run it, and only it. It must **fail for the right reason**: a failing assertion or a missing behavior. An import error, syntax error or broken fixture doesn't count. Fix the test setup until it fails properly.
3. If it passes immediately, the behavior already exists or the test is wrong. Investigate before moving on.

**GREEN**
4. Write the **minimum** production code to make it pass. Hard-coding is acceptable at this step if the next test will force the generalization.
5. Run the test, then the related suite. Everything that passed in the baseline must still pass.

**REFACTOR**
6. With everything green, improve the design of both code and tests: remove duplication, clarify names (use the terms from `agreed_terms.md`), extract functions, apply the patterns and folder structure from the conventions. Don't add behavior.
7. Run the formatter, linter and type checker, then the suite. Everything stays green.
8. Commit if the user chose per-cycle commits (for example `test: …` + `feat: …`, or one commit, depending on the conventions), and push, so CI runs on the draft PR.

When all of a task's scenarios are done, tick its checkbox in `tasks.md` (`- [x]`), commit if the user chose per-task commits, push, and update the scenario → test table in the PR body (`gh pr edit <n> --body-file <file>`).

**When stuck:** if a test resists going green after a couple of honest attempts, step back. The step may be too big (write a smaller test), the design may need a seam (refactor under green first), or the spec may be unclear (ask).

## 4. Code quality during the work
- Follow `project-conventions.md` for formatting, naming, imports, typing, docstrings, error handling, logging and folder placement. Follow `tech-stack.md` for libraries; adding a new dependency needs the user's approval and a note in the proposal or design.
- Tests must be deterministic: no real time, randomness or network unless controlled; isolated data; no test order dependence.
- Mock only at boundaries you own or wrap. Prefer real objects and in-memory or containerized dependencies where the conventions allow.
- Security and compliance from the conventions apply: validate input, no secrets in code, no personal data in logs or test fixtures (use fake data).
- **Brownfield:** keep public APIs and schemas backward compatible, use additive migrations, follow existing patterns even where you'd choose differently, and never remove existing code unless the proposal explicitly says so.

## 5. Verify the change
All of these must hold before asking for review:
- [ ] Every task in `tasks.md` is ticked
- [ ] Every scenario in the traceability table has a passing test
- [ ] The full suite is green (compared with the baseline: no new failures)
- [ ] Formatter, linter and type checker are clean; no new warnings
- [ ] Coverage meets the threshold in the conventions, if one exists
- [ ] CI on the PR is green (`gh pr checks <n>`), or the user knows why it isn't
- [ ] **Proposal check:** the diff implements everything in "What Changes" and the spec deltas; nothing beyond them; the decisions in `design.md` were followed; affected code matches "Impact" (or the proposal was updated with approval)
- [ ] The "Review checklist" items from `project-conventions.md` pass
- [ ] The branch is up to date with `main`. If `main` moved, rebase (`git fetch origin && git rebase origin/main`), re-run the suite, and push with `git push --force-with-lease` (feature branch only)

If anything fails, go back to step 3.

### 5.1 Independent adversarial review
Once the checklist passes, mark the PR ready (`gh pr ready <n>`) and run the `adversarial-review` skill on it (PR number or change-id). It must run in a **clean context** that hasn't seen this implementation. In Claude Code the skill forks its own subagent; in other agents, start a fresh subagent or ask the user to run it in a new session. Don't pass it your notes or explanations: the code and the specs must stand on their own.

The review posts a comment-only review on the PR and writes `reviews/<change-id>-<date>.md`. Then:
- **Request changes** (any Blocker), or **Approve with changes** (Majors): show the findings to the user. Fix the ones they accept with the same red → green → refactor cycle: a fix that changes behavior starts with a failing test. Use new commits that mention the finding IDs (for example `fix(booking): mask CPF in audit log (B1)`), and never force-push reviewed commits away. Push, then run `adversarial-review` again. It re-checks the earlier findings and reviews only the new diff.
- After each fix round, post one PR comment listing each finding as fixed (with commit), rejected (with the user's reason) or deferred (with a follow-up). Record rejected findings that matter for the future in `design.md`.
- **Approve**: list any Minor, Nit or Question items for the user and continue.
- Stop after 3 review rounds without reaching Approve, and ask the user how to proceed.

The user can skip the review explicitly. Record that in the PR body and in the step 7 report.

## 6. Hand off the pull request
- If the change affects anything the README describes (features, setup, requirements, configuration, commands, documented interfaces, paths), update the affected README sections in the same PR, keeping its language and structure. Commit (`docs(readme): …`).
- Update `implementation-plan.md` on the branch: status `in review`, with the PR link. Commit and push.
- Update the PR body: final scenario → test table, review verdict with the report path, and any proposal changes made during implementation.
- Make sure the PR is marked ready, not draft.
- **Don't merge, approve or archive.** Tell the user the PR is ready, and that `ship-change` will archive the OpenSpec change and merge it once they give the go-ahead.

## 7. Report
Finish briefly with:
- PR link and status (ready for merge, or what's blocking it)
- Number of tests added, by level
- Files changed (for example `git diff --stat origin/main...HEAD`)
- Review verdict and report path, findings fixed and findings rejected (or that the user skipped the review)
- Any proposal updates made during implementation, and why
- Follow-ups noticed but left out of scope
- Next step: review the PR and run `ship-change` when you want it merged

## Guardrails
- One change per run, one branch and one PR per change. Don't start the next change automatically.
- If the proposal turns out to be wrong in a way that changes scope, stop and ask the user. They may want to revise the proposal, or split the change.
- Never push to `main`, force-push to a branch other than the change's own, or rewrite commits that have already been reviewed.
- Keep the user's language for messages, commit bodies and the PR description when the conventions don't say otherwise. Code, identifiers, commit types and OpenSpec keywords follow the conventions.
