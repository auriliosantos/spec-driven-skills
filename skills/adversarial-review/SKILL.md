---
name: adversarial-review
description: "Adversarial, read-only review of a pull request (or local changes) against the OpenSpec proposal, project conventions, tech stack and folder structure. Posts verified findings by severity, with proposed fixes, as a comment-only PR review; never edits code or approves."
argument-hint: "[pr-number | change-id | base-ref | commit-range]"
context: fork
agent: general-purpose
background: false
disallowed-tools: Edit, NotebookEdit
---

# Adversarial review

Review what changed as a skeptical, independent reviewer. Assume the change is wrong until the evidence says otherwise, then try to refute each problem you find before reporting it. You **report**; you never fix.

**Argument (optional):** a pull request number, an OpenSpec change-id, a base ref (`main`, `HEAD~1`), or a commit range (`abc123..def456`).

**Output:**
- A **comment-only review on the pull request**, with inline comments on the lines concerned (when reviewing a PR)
- `reviews/<change-id or branch>-<YYYY-MM-DD>.md`, a local copy of the full report
- A short summary with the verdict

## Isolation and read-only rules
- **Run in a clean context.** In Claude Code this skill runs as a forked subagent with no conversation history. In other agents, run it in a fresh subagent if one is available, otherwise in a new session. Never review in the same context that wrote the code.
- **Inputs come only from the repository:** the diff, the files it touches, `project-conventions.md`, `tech-stack.md`, `agreed_terms.md`, the OpenSpec change and specs, the scope's MVP section. Don't rely on the implementer's explanations, chat or notes; the code and the specs must stand on their own.
- **Read-only.** Don't edit, format, stage, commit, push, stash, check out, reset or install anything. Read-only commands are fine: `git fetch`, `git diff`, `git log`, `git show`, `git merge-base`, search, `gh pr view/diff/checks`, and running the existing tests, linters and type checkers (without auto-fix flags such as `--fix` or `--write`).
- **The only things you write are the report file and the PR review.** The review is always comment-only (`COMMENT`), never `APPROVE` or `REQUEST_CHANGES`: the agent shares the author's GitHub account, GitHub doesn't let authors approve their own PRs, and merge approval belongs to the human. Don't resolve review threads, edit the PR, add labels, or merge.

## 1. Determine what changed
**Find the pull request.** Use the PR number if given. Otherwise look for an open PR for the current branch or for the change-id's branch (`gh pr view --json number,url,baseRefName,headRefName,headRefOid,isDraft,title,body`, or `gh pr list --head <branch>`). If the GitHub CLI isn't available or signed in, or there's no PR, review locally (below) and skip posting.

**PR mode (preferred)**
- The diff under review is the PR's diff against its base: `git fetch origin <base> <head-branch>`, then `git diff origin/<base>...<headRefOid>` (or `gh pr diff <n>`). Record the reviewed head sha (`headRefOid`).
- Read files as they are at the PR head with `git show <headRefOid>:<path>`, so you never need to check anything out.
- Run tests and tools locally only if the current checkout is exactly the PR head (`git rev-parse HEAD` equals `headRefOid` and the tree is clean). Otherwise use the PR's CI results (`gh pr checks <n>`) and say so under "Review limits".
- Uncommitted local changes are not part of the PR. Ignore them, and mention them in "Review limits" if present.
- Read the PR's earlier reviews and comments (`gh pr view <n> --comments`, or `gh api repos/{owner}/{repo}/pulls/<n>/reviews`) to detect a re-review (step 8).

**Local mode (no PR)**
- **Base:** if an argument is given, use it. If it's a change-id, also use that change's proposal and tasks. Otherwise use `git merge-base <default-branch> HEAD` as the base, where the default branch is `main` or `master` (or what `git symbolic-ref refs/remotes/origin/HEAD` says).
- The diff under review = base → `HEAD` **plus** uncommitted and untracked changes (`git diff <base>`, `git status --porcelain`).
- If you're on the default branch with nothing ahead of it, review the last commit (`HEAD~1..HEAD`) plus uncommitted changes, and say so in the report.

**Both modes**
- **Find the proposal:** the argument; otherwise the change-id in the PR title or branch name; otherwise an open change in `openspec/changes/` whose "Affected code" matches the diff. If none fits, review without a proposal and say so.
- Also check the PR itself against the "Git workflow" section of `project-conventions.md`: branch name, PR title format, size, body filled in (template, scenario → test table), commit messages, and that the branch is up to date with its base. Report problems as Minor findings (Major if the PR mixes unrelated changes).
- List the files changed with lines added/removed, and note the mode (greenfield or brownfield, from `implementation-plan.md` or the repo history).
- **Large diffs (over ~1,500 changed lines):** review the riskiest files first (security, data access, migrations, public APIs, domain logic), then the rest. Say in the report if anything got only a light pass.

## 2. Load the standards
Read and keep the references you'll cite:
- OpenSpec: `proposal.md`, `tasks.md`, `design.md`, the spec deltas, and `openspec/AGENTS.md` if present
- `project-conventions.md` (including its review checklist and folder structure)
- `tech-stack.md` (decisions and approved dependencies)
- `agreed_terms.md` (domain vocabulary)
- The scope's `## MVP` and `backlog.md` (to spot scope creep)

If a standards file is missing, review against what exists and list the gap under "Review limits".

## 3. Run the mechanical checks
Run the project's formatter check, linter, type checker and test suite, using the commands in `project-conventions.md` or the project's config. Record the results as facts.
- Report tool failures as **one finding per tool**, with counts and the command to fix them, not one finding per line.
- A failure that also happens on the base commit is pre-existing. Decide this only from evidence you can read without changing the working tree (CI results for the base commit, or failures confined to files the diff doesn't touch); otherwise mark it "not verified as new".
- Don't repeat in your own findings anything a tool already reports.

## 4. Hunt (assume the change is wrong)
Go through the diff with these questions:

**Spec compliance (both directions)**
- Is every requirement and `#### Scenario:` in the deltas implemented, and does each have a test that checks the scenario's THEN?
- Is there behavior in the diff that no scenario asks for (scope creep, backlog features, speculative abstractions)?
- Were the decisions in `design.md` followed? Does "Affected code" in the proposal match what changed?
- Are tasks ticked in `tasks.md` that the diff doesn't actually do?

**Test integrity**
- Diff the test files specifically. Were assertions loosened, expected values changed, tests skipped, deleted or marked xfail, or coverage thresholds lowered?
- Do tests actually exercise the behavior, or do they only check mocks? Are they deterministic (time, randomness, network, order)?

**Correctness**
- Edge cases: empty, null, limits, duplicates, time zones, encoding
- Error paths and failure handling; partial failures; transactions and rollback; concurrency and race conditions
- Data migrations: reversible? Safe on existing data? Backward compatible?

**Security and compliance**
- Input validation, injection, authorization checks on every new entry point, secrets in code or config
- Personal or sensitive data in logs, errors, responses or test fixtures (LGPD/GDPR), data retention

**Tech stack and dependencies**
- New dependencies or services not in `tech-stack.md`; libraries used against the stack's decisions; deprecated APIs for the stated versions

**Conventions and structure**
- Folder placement and module boundaries per `project-conventions.md`; layering violations
- Naming against conventions and `agreed_terms.md` (synonyms of agreed terms count)
- Error handling, logging and typing per conventions; review-checklist items tools can't catch

**Documentation**
- Does the README (and the usage docs it links to) still describe the project correctly after this change: features, setup, requirements, configuration, commands, documented interfaces, paths? A missing update is Minor, or Major when the README's setup or usage instructions would now fail.

**Brownfield**
- Removed or changed existing behavior that the proposal doesn't call for; broken backward compatibility; existing conventions not followed

## 5. Refute (try to prove each finding wrong)
For every candidate finding, argue the other side before keeping it:
- Does the cited rule really say that? Quote or point to the exact section.
- Is there a justification in the proposal, `design.md`, the conventions' divergences table, or an explicit project decision?
- Is the code path reachable? Can you build the failure scenario concretely (input or state → wrong result)? Read the surrounding code, callers and tests to check.
- Is it introduced by this diff, or pre-existing?

Then classify it:
- **Confirmed**: the rule and the failure scenario hold up.
- **Plausible**: you couldn't settle it either way; say what would settle it.
- **Dropped**: refuted. Don't report it.

"No findings" is a valid result. Don't pad the report.

## 6. Severity
| Severity | Use for |
|---|---|
| **Blocker** | Security vulnerability; data loss or corruption; personal data exposed; behavior that contradicts a spec scenario; build or tests broken by this change; a weakened or deleted test hiding a failure |
| **Major** | A scenario not implemented or not tested; scope creep beyond the proposal; a dependency or technology outside `tech-stack.md`; a `design.md` decision ignored; a non-reversible or unsafe migration; a correctness bug in an edge case |
| **Minor** | A convention, structure or naming violation that no tool catches; vocabulary inconsistent with `agreed_terms.md`; maintainability issues with a clear cost |
| **Nit** | Style or polish. Report at most 5; summarize the rest in one line. |
| **Question** | Intent is unclear and you can't tell whether it's a defect. Ask, don't guess. |

Pre-existing problems you notice go in a separate section and never set the verdict. In brownfield code, never propose removing existing code as a fix for a pre-existing problem.

## 7. Write the report
Create `reviews/` if needed. Use stable IDs (B1, M1, m1, N1, Q1) so a fix round can refer to them.

```markdown
# Adversarial Review — <change-id or branch>

> Date: <YYYY-MM-DD> · PR: #<n> <url> | none · Base: <ref> (<sha>) → Head: <sha> [+ uncommitted]
> Proposal: openspec/changes/<id> | none found · Mode: greenfield | brownfield
> Verdict: **Request changes** | **Approve with changes** | **Approve**

## Summary
<2–4 sentences: what the change does, overall assessment, top risks. Counts per severity.>

## Mechanical checks
| Tool | Command | Result |
|---|---|---|

## Spec coverage
| Requirement | Scenario | Implemented | Tested | Notes |
|---|---|---|---|---|

## Findings

### B1 — <short title>  · Blocker · Confirmed
- **Where:** `path/to/file.py:42-58`
- **Rule:** <convention section / spec scenario / tech-stack decision, with file reference>
- **Problem:** <what is wrong>
- **Failure scenario:** <concrete input or state → wrong result>
- **Proposed fix:** <what to change; a short code sketch only if it clarifies>
- **Why fix it:** <cost of not fixing; plus benefits, trade-offs or risks of the fix, only those that apply>

### M1 — ...

## Questions
### Q1 — ...

## Pre-existing issues (not caused by this change)
- ...

## Review limits
- <missing standards files, areas only lightly reviewed, tools that couldn't run>
```

**Verdict rule:** any Blocker → **Request changes**. Majors but no Blockers → **Approve with changes**. Only Minor, Nit or Question → **Approve** (listing them). A Plausible finding counts toward the verdict only if it's Blocker severity, and then the verdict says so.

## 8. Post the review on the pull request (PR mode)
Post **one** review with event `COMMENT`, through the API so inline comments go with it:

```bash
gh api repos/{owner}/{repo}/pulls/<n>/reviews --method POST --input review.json
```

`review.json` (write it to a temporary file outside the repository, for example under `/tmp`):
```json
{
  "commit_id": "<reviewed head sha>",
  "event": "COMMENT",
  "body": "<!-- adversarial-review verdict=<approve|approve-with-changes|request-changes> head=<sha> -->\n## Adversarial review: <Verdict>\n<summary, counts per severity, mechanical checks, spec coverage table, Questions, pre-existing issues, review limits>",
  "comments": [
    { "path": "src/booking/service.py", "line": 58, "side": "RIGHT",
      "body": "**B1 · Blocker · Confirmed**: <title>\n\n<problem, rule with source, failure scenario, proposed fix, why fix it>" }
  ]
}
```
- The first line of the body must be the hidden marker exactly as shown: `ship-change` uses it to find the latest verdict and the head sha it applies to.
- Put each finding as an inline comment on a line **inside the diff** (use `start_line` + `line` for ranges). Findings on lines outside the diff, or on the PR as a whole, go in the review body.
- If the inline post is rejected (for example a line not in the diff), move those findings into the body and post again. Never post more than one review per run.
- If posting fails entirely, say so in the summary; the report file still stands.

## 9. Re-review mode
If an earlier agent review exists on the PR (a review whose body starts with `<!-- adversarial-review`), or an earlier report for the same change exists in `reviews/`, this is a re-review:
- Check each earlier finding: **fixed**, **not fixed**, or **partly fixed**, with evidence (commits that mention the finding ID, and the code at the new head). Take into account the author's PR comments marking findings as rejected or deferred; don't re-raise a rejected finding unless you have new evidence, and keep its severity visible in the summary.
- Review only the diff since the previous review's head sha for new problems (`git diff <previous-head>...<new-head>`). If that history was rewritten (the old sha is gone), review the whole PR again and say so.
- Keep the earlier finding IDs; number new findings after them.
- Write a new dated report that links to the previous one, and post a new review.

## 10. Return
Reply with: the verdict, counts per severity, the IDs and titles of Blockers and Majors, the PR review link, and the report path. Nothing else: the caller reads the PR or the file for details.

## Guardrails
- Every finding needs a location, a rule with its source, and a failure scenario. Without a source or scenario it's an opinion: leave it out, or put it under Questions.
- Review the change, not the author. No speculation about intent beyond what Questions are for.
- The local report in `reviews/` is a working copy; the PR review is the record. Don't commit the report yourself.
- Keep the user's language for prose. Code, paths and OpenSpec keywords stay as they are.
