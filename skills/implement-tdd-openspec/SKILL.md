---
name: implement-tdd-openspec
description: "Implement an OpenSpec change proposal with strict red-green-refactor TDD, following project-conventions.md and tech-stack.md, then have it adversarially reviewed and archive it."
---

# Implement an OpenSpec change with TDD

Take one OpenSpec change and implement it test-first, in red → green → refactor cycles. The result is maintainable code that does what the spec says, no more and no less, following `project-conventions.md` and `tech-stack.md`. Then verify it against the proposal and archive it.

**Argument:** a change-id. If none is given, take the first change with status `proposed` in `implementation-plan.md` whose dependencies are done, and confirm it with the user. Otherwise, list `openspec list` and ask.

## Core rules
- **No production code without a failing test that needs it.** The only exceptions are pure scaffolding and config (project setup, build files, migrations needed for a test to run); note those in the commit.
- **Never weaken a test to make it pass.** Don't delete it, skip it, loosen its assertion, or edit its expected value during the green step. If a test is wrong, stop, explain why, and fix it as its own step.
- **The spec is the contract.** Implement what the scenarios require (YAGNI). If the spec is ambiguous, contradictory or wrong, stop and ask. With the user's approval, update the proposal's deltas first, then the code. Never drift silently.
- **Stay inside the change.** No unrelated refactors, fixes or upgrades. Note them under Follow-ups instead.

> **Asking questions:** use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## 1. Prepare
- Read the change: `proposal.md`, `tasks.md`, `design.md` (if present), and every spec delta under `openspec/changes/<id>/specs/`.
- Read `project-conventions.md`, `tech-stack.md`, `agreed_terms.md`, and `openspec/AGENTS.md` if present. The project's OpenSpec instructions win over this file for OpenSpec commands and formats.
- Run `openspec validate <id> --strict` (if the CLI exists). Fix format problems only; anything that changes meaning needs the user's approval.
- Check dependencies: every change listed in "Depends on" must already be implemented or archived. If not, stop and say which.
- Git:
  - The working tree should be clean; if it isn't, ask how to proceed.
  - Create a branch following the branch convention in `project-conventions.md` (for example `feat/<change-id>`).
  - Ask once whether to commit after each cycle, after each task, or not at all (leave changes uncommitted). Follow the commit format in the conventions.
- **Baseline:** run the full test suite, linter, formatter check and type checker. Record any pre-existing failures. Don't fix them, and don't let them hide new failures.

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
8. Commit if the user chose per-cycle commits (for example `test: …` + `feat: …`, or one commit, depending on the conventions).

When all of a task's scenarios are done, tick its checkbox in `tasks.md` (`- [x]`), and commit if the user chose per-task commits.

**When stuck:** if a test resists going green after a couple of honest attempts, step back. The step may be too big (write a smaller test), the design may need a seam (refactor under green first), or the spec may be unclear (ask).

## 4. Code quality during the work
- Follow `project-conventions.md` for formatting, naming, imports, typing, docstrings, error handling, logging and folder placement. Follow `tech-stack.md` for libraries; adding a new dependency needs the user's approval and a note in the proposal or design.
- Tests must be deterministic: no real time, randomness or network unless controlled; isolated data; no test order dependence.
- Mock only at boundaries you own or wrap. Prefer real objects and in-memory or containerized dependencies where the conventions allow.
- Security and compliance from the conventions apply: validate input, no secrets in code, no personal data in logs or test fixtures (use fake data).
- **Brownfield:** keep public APIs and schemas backward compatible, use additive migrations, follow existing patterns even where you'd choose differently, and never remove existing code unless the proposal explicitly says so.

## 5. Verify the change
All of these must hold before archiving:
- [ ] Every task in `tasks.md` is ticked
- [ ] Every scenario in the traceability table has a passing test
- [ ] The full suite is green (compared with the baseline: no new failures)
- [ ] Formatter, linter and type checker are clean; no new warnings
- [ ] Coverage meets the threshold in the conventions, if one exists
- [ ] **Proposal check:** the diff implements everything in "What Changes" and the spec deltas; nothing beyond them; the decisions in `design.md` were followed; affected code matches "Impact" (or the proposal was updated with approval)
- [ ] The "Review checklist" items from `project-conventions.md` pass

If anything fails, go back to step 3. Don't archive a partly done change.

### 5.1 Independent adversarial review
Once the checklist passes, run the `adversarial-review` skill with the change-id. It must run in a **clean context** that hasn't seen this implementation. In Claude Code the skill forks its own subagent; in other agents, start a fresh subagent or ask the user to run it in a new session. Don't pass it your notes or explanations: the code and the specs must stand on their own.

Then act on its report (`reviews/<change-id>-<date>.md`):
- **Request changes** (any Blocker), or **Approve with changes** (Majors): show the findings to the user. Fix the ones they accept with the same red → green → refactor cycle: a fix that changes behavior starts with a failing test. Then run `adversarial-review` again. It re-checks the earlier findings and reviews only the new diff.
- Findings the user rejects: note them and the reason in the report's follow-up, or in `design.md` if the decision matters for the future.
- **Approve**: list any Minor, Nit or Question items for the user and continue.
- Stop after 3 review rounds without reaching Approve, and ask the user how to proceed.

The user can skip the review explicitly. Record that in the step 7 report.

## 6. Archive
- Show a short summary (scenarios covered, tests added, files changed, review verdict) and **ask for confirmation**. Archiving merges the deltas into `openspec/specs/`.
- Run the project's archive command, usually `openspec archive <change-id>`. Follow `openspec/AGENTS.md` if it says otherwise.
- Run `openspec validate --strict` on the resulting specs, and check that the change moved to `openspec/changes/archive/`.
- Update `implementation-plan.md`: set the status to `done`, and note the archive date.
- Commit the archive if the user chose to commit. Don't push, merge or open a PR unless the user asks.

## 7. Report
Finish briefly with:
- Change implemented and archived (or what's blocking it)
- Number of tests added, by level
- Files changed (for example `git diff --stat main...HEAD`)
- Review verdict and report path, findings fixed and findings rejected (or that the user skipped the review)
- Any proposal updates made during implementation, and why
- Follow-ups noticed but left out of scope
- The next change in `implementation-plan.md` whose dependencies are now met

## Guardrails
- One change per run. Don't start the next change automatically.
- If the proposal turns out to be wrong in a way that changes scope, stop and ask the user. They may want to revise the proposal, or split the change.
- Keep the user's language for messages and docs. Code, identifiers and OpenSpec keywords follow the conventions.
