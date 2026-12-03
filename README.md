# Spec-Driven Skills

Eight agent skills that take a project from a **scope document** to **tested, reviewed, spec-driven code merged through GitHub pull requests**. Each skill does one step, writes its result to a markdown file (or a branch and PR), and the next skill reads it.

The repository also holds a standalone skill, [`pii-safe-analysis`](#pii-safe-analysis), for analyzing spreadsheets with personal data the agent never gets to see.

They follow the open [Agent Skills](https://agentskills.io) format (`SKILL.md` folders), so they work in **Claude Code**, **OpenAI Codex**, **Google Antigravity (`agy`)** and **OpenCode**.

```
scope.md
   │
   ├─ 1. scope-ubiquitous-language ──► agreed_terms.md, scope_review.md
   ├─ 2. define-mvp ─────────────────► scope.md (MVP only), backlog.md
   ├─ 3. propose-tech-stack ─────────► tech-stack.md
   ├─ 4. project-conventions ────────► project-conventions.md
   ├─ 5. implementation-plan-openspec ► implementation-plan.md, openspec/changes/*
   │
   │  per change:
   ├─ 6. implement-tdd-openspec ─────► branch feat/<change> + pull request (TDD commits)
   ├─ 7. adversarial-review ─────────► comment-only PR review + reviews/<change>-<date>.md
   │      (fix findings with 6, re-review with 7)
   └─ 8. ship-change ────────────────► archive OpenSpec change, squash-merge into main
                                       (only after your explicit go-ahead)
```

## The skills

| # | Skill | What it does | Output |
|---|---|---|---|
| 1 | [`scope-ubiquitous-language`](skills/scope-ubiquitous-language/SKILL.md) | Builds a shared vocabulary (DDD *ubiquitous language*) from the scope. Flags synonyms, ambiguous or undefined terms, vague statements ("fast", "manage", "etc.") and contradictions between sections, proposes fixes, and applies the ones you accept. | `agreed_terms.md`, `scope_review.md`, updated scope |
| 2 | [`define-mvp`](skills/define-mvp/SKILL.md) | Has you prioritize features through concrete scenarios ("it's launch day and this feature is missing — what happens?", "could someone do it by hand for the first 20 users?"). Checks dependencies and that the MVP covers the core job end to end. | Scope reduced to the MVP, `backlog.md` with the rest |
| 3 | [`propose-tech-stack`](skills/propose-tech-stack/SKILL.md) | Asks about maintainability (team, skills, lifespan, ops), budget and user load. Compares 2–3 stack options and avoids over-engineering. Ties every choice to a requirement. | `tech-stack.md` |
| 4 | [`project-conventions`](skills/project-conventions/SKILL.md) | Researches official and community conventions for each language and framework in the stack (e.g. PEP 8 and Ruff for Python): formatting, naming, folder structure, testing, git workflow. Maps each rule to a tool setting. On an existing codebase it documents what's actually there. | `project-conventions.md` |
| 5 | [`implementation-plan-openspec`](skills/implementation-plan-openspec/SKILL.md) | Breaks the MVP into small, ordered [OpenSpec](https://github.com/Fission-AI/OpenSpec) change proposals. **Greenfield** mode applies YAGNI and starts with a walking skeleton. **Brownfield** mode maps the existing code first and never proposes removing code unless you ask. | `implementation-plan.md`, `openspec/changes/<id>/` |
| 6 | [`implement-tdd-openspec`](skills/implement-tdd-openspec/SKILL.md) | Creates a branch from fresh `main` and opens a draft PR. Implements one OpenSpec change with strict red → green → refactor, following the conventions: maps each scenario to a test and never weakens a test to make it pass. Checks the result against the proposal, has it reviewed (skill 7) and fixes accepted findings test-first. Run it again on the same branch to resume. Never merges. | Branch + pull request ready to merge |
| 7 | [`adversarial-review`](skills/adversarial-review/SKILL.md) | Read-only review of the **pull request** in a **clean context**. Checks spec coverage both ways, test integrity, correctness, security/LGPD, tech stack, conventions, folder structure and the PR itself. Tries to refute each finding before reporting it. Every finding needs a location, a cited rule and a failure scenario. Posts findings by severity (Blocker / Major / Minor / Nit / Question) as a **comment-only** PR review with inline comments, each with a proposed fix and why it matters. Never edits code or approves. Also works without a PR, on local changes. | PR review with a verdict, local `reviews/<change>-<date>.md` |
| 8 | [`ship-change`](skills/ship-change/SKILL.md) | Checks that the PR is ready: current review verdict, CI, unresolved threads, up to date with `main`, OpenSpec valid, and whether the README needs updating (if so, it drafts the update for your approval). Shows you the results and the exact squash commit, and waits for **your explicit go-ahead**. Then it archives the OpenSpec change, merges (squash by default), deletes the branch and updates the plan. Never bypasses branch protection. Only runs when you call it. | Merged PR, archived change |

**Shared principles:** the skills propose and you decide. Nothing is applied without your confirmation, and nothing reaches `main` without your explicit go-ahead. Content is never silently dropped, and every decision goes into a `## Decisions log` in the scope. Output follows the language of your scope (e.g. Portuguese), while OpenSpec keywords stay in English.

## pii-safe-analysis

| Skill | What it does | Output |
|---|---|---|
| [`pii-safe-analysis`](skills/pii-safe-analysis/SKILL.md) | Writes statistical analysis scripts for a CSV or XLSX with personal data (patients, employees, customers) **that the agent can never read**. The data lives on a separate Windows account. The agent works from header names, or from a profile with types and value *shapes* (`99/99/9999`) but no values. It tests each script on synthetic data, and you run it on the data account. Every script drops PII before building results, shows groups under 5 people as `<5`, and ends with a check that scans the outputs for CPF, CNS, email, phone and CEP patterns and for raw values of the PII columns. You copy back only results you've approved. | `analysis_<slug>.py`, aggregate results (`summary.md`, `results.json`, charts) |

How it keeps PII away from the agent:

- **Separate accounts.** The agent runs on a standard (non-admin) Windows user. The data sits in another account's profile, which Windows permissions keep it out of.
- **You carry everything across.** Scripts go one way and checked results come back. The agent never runs anything against real data.
- **Checks on your side.** You review a *copy* of each script before running it with `python -I`. The script's own check must print `CHECK OK` before you release results.
- **Errors without values.** A failing script prints only the error type and line numbers, because pandas error messages often quote cell values.

Setup takes about 15 minutes: see [SETUP-WINDOWS.md](skills/pii-safe-analysis/SETUP-WINDOWS.md). Then:

```text
> /pii-safe-analysis headers: prontuario; DataNascimento; sexo; nome_exame; dose_mci; data_exame; cidade
```
The agent confirms which columns are PII (here `prontuario` and `DataNascimento`) and asks how quasi-identifiers like `cidade` may appear. It asks what you want to know, for example dose by exam type and age band. It writes `to-admin\analysis_dose-by-age.py`, tests it on fake data and gives you the steps to run it on the data account. When you say the results are back, it reads only `to-claude\dose-by-age\` and reports.

> This reduces risk but doesn't replace your institution's rules. With health data (LGPD, HIPAA, GDPR), confirm with your data protection officer whether even aggregate results may go to an external AI service.

## Example: using them together

Say you have a one-page `scope.md` for an exam-scheduling system for a hospital.

```text
> /scope-ubiquitous-language scope.md
```
The agent finds that "patient", "user" and "client" mean the same thing and asks which to keep. It notices "reports" is listed both in scope and out of scope, and asks you to resolve it. It turns "the system must be fast" into a placeholder criterion for you to confirm. Result: `agreed_terms.md` (Patient, Appointment, Exam Slot, Scheduler…) and a cleaner scope.

```text
> /define-mvp scope.md
```
It confirms the target user (the scheduling clerk) and the core job (book an exam slot for a patient). Then it asks scenario questions: *"Launch day, a clerk books an exam, but SMS reminders don't exist yet. What happens?"* → workaround exists → **Next**. LGPD consent is marked non-negotiable. Result: the scope keeps 7 MVP features, and `backlog.md` gets 12 more, each with a "revisit when" trigger.

```text
> /propose-tech-stack scope.md
```
It asks who maintains the system (a small internal IT team that knows Python), the budget (on-prem, no paid licenses) and the load (~80 clerks, business hours). It compares options and recommends, say, a Django modular monolith on PostgreSQL, with the reasoning in `tech-stack.md`.

```text
> /project-conventions
```
It researches PEP 8, Ruff, the Django project layout, pytest conventions and Conventional Commits, and asks two real choices (line length, folders by feature or by layer). Result: `project-conventions.md`, plus an offer to create `.editorconfig`, `pyproject.toml` and pre-commit config.

```text
> /implementation-plan-openspec greenfield
```
It proposes 6 changes: `add-walking-skeleton` → `add-patient-registry` → `add-exam-slot-calendar` → `add-appointment-booking` → … You approve the order, and it writes the OpenSpec proposals and validates them.

```text
> /implement-tdd-openspec add-walking-skeleton
> /implement-tdd-openspec add-patient-registry
> ...
```
Each run creates `feat/<change-id>` from fresh `main` and opens a draft PR. It implements the change test-first, pushing as it goes so CI runs, and checks the result against the proposal. Then it marks the PR ready and calls `adversarial-review` in a fresh context. Say the review posts two inline comments on the PR: a new endpoint logs the patient's CPF (Blocker), and one scenario has no test (Major). You accept both. The fixes are made test-first in new commits that mention `B1` and `M1`, and a re-review checks only those findings and the new commits. The PR ends ready to merge.

```text
> /ship-change 12
```
It checks the review verdict, CI, open threads and whether the branch is up to date, and shows you the exact squash commit, `feat(booking): add appointment booking (add-appointment-booking)`. You say "merge". It archives the OpenSpec change, squash-merges, deletes the branch and tells you which change is next.

You can also run the review on its own:

```text
> /adversarial-review 12          # a pull request
> /adversarial-review             # or local changes since the branch left main
> /adversarial-review HEAD~3      # or a ref, a commit range, or a change-id
```

## GitHub flow

The skills follow a short-lived-branch workflow. `project-conventions` writes the rules into the "Git workflow" section of `project-conventions.md`, which skills 6–8 follow, and can set up the GitHub side for you.

| | Default |
|---|---|
| Branches | One OpenSpec change per branch and PR, created from fresh `origin/main`, named `<type>/<change-id>` |
| Commits | Conventional Commits mentioning the change-id; red-test commits are fine on the branch |
| Pull requests | Draft from the first commit (so CI runs), ready when done, about 400 changed lines at most, body from the PR template |
| Review | Agent reviews are **comment-only**: they run on the author's GitHub account, and GitHub doesn't let authors approve their own PRs |
| Merge | **Squash** (one commit per change on `main`), branch up to date first, branch deleted after |
| Merge approval | **Always a human**, explicitly, through `ship-change` |
| Never | Commit to or force-push `main`, merge with failing CI, bypass branch protection |

Why squash: one change gives one commit on `main` that passed CI as a whole, so `git bisect` stays reliable and the TDD red commits never reach `main`. The step-by-step history stays in the PR. If a project prefers merge commits or rebase-and-merge, it sets that in `project-conventions.md`.

`project-conventions` can also create a PR template, `CODEOWNERS` and a CI workflow, and apply the repository's merge settings and branch protection (squash only, required checks, no force pushes). It asks before changing any repository setting.

> Invocation differs slightly per agent: `/skill-name` in Claude Code and Antigravity, `$skill-name` (or `/skills`) in Codex. In OpenCode you can also just ask ("run the define-mvp skill on scope.md"). Every agent can also pick the right skill from a plain request.

## Installation

Clone the repository once (recommended: a path you won't move, so symlinks keep working and `git pull` updates every agent):

```bash
git clone https://github.com/auriliosantos/spec-driven-skills.git ~/spec-driven-skills
cd ~/spec-driven-skills
```

### Quick install (any agent)

```bash
./install.sh claude              # or: codex | antigravity | opencode | all
./install.sh --project codex     # into the current project instead of your home folder
./install.sh --copy claude       # copy instead of symlink
```

| Agent | User-level folder (`./install.sh <agent>`) | Project folder (`--project`) |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Antigravity CLI | `~/.gemini/antigravity-cli/skills/` | `.agents/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.agents/skills/` |

Tip: `.agents/skills/` in a project is read by Codex, Antigravity and OpenCode, so one project-level install serves all three.

### Windows

`install.sh` needs Bash (Git Bash or WSL). In plain PowerShell, copy the folders instead, e.g. for Claude Code:
```powershell
New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null
Copy-Item -Recurse skills\* $HOME\.claude\skills\
```

### Claude Code

**Option A: plugin marketplace** (versioned, updates with one command). In a Claude Code session:
```text
/plugin marketplace add auriliosantos/spec-driven-skills
/plugin install spec-driven-skills@spec-driven-skills
```
Update later with `/plugin marketplace update spec-driven-skills`. Plugin skills are namespaced, e.g. `/spec-driven-skills:define-mvp`.

**Option B: skills folder** (short names like `/define-mvp`):
```bash
./install.sh claude            # symlinks into ~/.claude/skills/
```
Check with `/skills` in a session.

### OpenAI Codex (CLI, IDE extension, app)

Codex reads skills from `~/.agents/skills/` (personal) and `.agents/skills/` (repository).
```bash
./install.sh codex
```
Restart Codex, then run `/skills` or type `$` to mention a skill, e.g. `$define-mvp`. You can also ask the built-in `$skill-installer` to install them from this repository's GitHub URL.

### Google Antigravity CLI (`agy`)

**Option A: plugin** (the repo is a valid plugin with a root `skills/` folder):
```bash
agy plugin install https://github.com/auriliosantos/spec-driven-skills
agy plugin list
```

**Option B: skills folder:**
```bash
./install.sh antigravity            # ~/.gemini/antigravity-cli/skills/
./install.sh --project antigravity  # .agents/skills/ in the current workspace
```
Each skill becomes a slash command, e.g. `/define-mvp`. The Antigravity desktop app and IDE read workspace skills from `.agents/skills/`.

### OpenCode

OpenCode reads `~/.config/opencode/skills/` and `.opencode/skills/`. It **also** reads `~/.claude/skills/` and `~/.agents/skills/`, so if you've already installed for Claude Code or Codex, there's nothing more to do.
```bash
./install.sh opencode
```

### Updating and uninstalling

- **Symlink installs:** `git pull` in the clone updates every agent.
- **Copy installs:** re-run with `--copy` after deleting the old folders.
- **Uninstall:** delete the skill folders (or symlinks) from the directories above, or `/plugin uninstall spec-driven-skills` / `agy plugin` for plugin installs.

## Requirements and notes

- **OpenSpec** (for skills 5, 6 and 8): install the [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec) and run `openspec init` in your project. Without it, the skills write the standard OpenSpec layout by hand and validate it manually. If your project has `openspec/AGENTS.md`, the skills follow it over their own templates, so they adapt to your OpenSpec version.
- **Web search** helps skills 3 and 4 check current versions, pricing and style guides. Without it, they mark facts as `(verify)`.
- **Questions:** the skills use structured multiple-choice questions where the agent supports them (e.g. `AskUserQuestion` in Claude Code), and plain numbered questions elsewhere.
- **GitHub CLI** (for skills 6–8): install [`gh`](https://cli.github.com) and run `gh auth login`. Without it, skills 6 and 7 fall back to plain git and local reports, and give you links for the GitHub steps; `ship-change` needs it.
- Skills 1–4 work with any stack; skills 5, 6 and 8 assume an OpenSpec workflow. Skill 7 works on any git repo and uses whichever standards files exist.
- **Clean context for reviews:** in Claude Code, `adversarial-review` runs as a forked subagent (`context: fork`) without your conversation history, with editing tools disabled. Other agents ignore those frontmatter fields, so run it in a fresh subagent or a new session.
- **Merges only on request:** in Claude Code, `ship-change` has `disable-model-invocation: true`, so it only runs when you type `/ship-change`. In other agents the skill itself still refuses to merge without your explicit go-ahead.
- `pii-safe-analysis` needs Python 3.9+ with `pandas` and `openpyxl` on the **data account** (`tabulate` for Markdown tables). The setup guide is written for Windows; the same idea works on Linux or macOS with two user accounts.

## Repository layout

```
.claude-plugin/
  plugin.json          # Claude Code plugin manifest
  marketplace.json     # lets the repo act as its own marketplace
skills/
  <skill-name>/SKILL.md
  pii-safe-analysis/
    SKILL.md
    SETUP-WINDOWS.md   # account separation and folder permissions
    scripts/pii_guard.py  # profile + output check, run on the data account
install.sh             # symlink/copy installer for all four agents
```

## Contributing

Issues and pull requests are welcome. Keep each skill self-contained in its own folder, with `name` matching the folder name (lowercase, hyphens) and a `description` under 1024 characters.

## License

[MIT](LICENSE)
