# Spec-Driven Skills

Seven agent skills that take a project from a **scope document** to **tested, spec-driven code**. Each skill does one step, writes its result to a markdown file, and the next skill reads it.

They follow the open [Agent Skills](https://agentskills.io) format (`SKILL.md` folders), so they work in **Claude Code**, **OpenAI Codex**, **Google Antigravity (`agy`)** and **OpenCode**.

```
scope.md
   │
   ├─ 1. scope-ubiquitous-language ──► agreed_terms.md, scope_review.md
   ├─ 2. define-mvp ─────────────────► scope.md (MVP only), backlog.md
   ├─ 3. propose-tech-stack ─────────► tech-stack.md
   ├─ 4. project-conventions ────────► project-conventions.md
   ├─ 5. implementation-plan-openspec ► implementation-plan.md, openspec/changes/*
   └─ 6. implement-tdd-openspec ─────► tested code, archived OpenSpec change  (repeat per change)
          └─ 7. adversarial-review ──► reviews/<change>-<date>.md  (clean context, read-only)
```

## The skills

| # | Skill | What it does | Output |
|---|---|---|---|
| 1 | [`scope-ubiquitous-language`](skills/scope-ubiquitous-language/SKILL.md) | Builds a shared vocabulary (DDD *ubiquitous language*) from the scope. Flags synonyms, ambiguous or undefined terms, vague statements ("fast", "manage", "etc.") and contradictions between sections, proposes fixes, and applies the ones you accept. | `agreed_terms.md`, `scope_review.md`, updated scope |
| 2 | [`define-mvp`](skills/define-mvp/SKILL.md) | Has you prioritize features through concrete scenarios ("it's launch day and this feature is missing — what happens?", "could someone do it by hand for the first 20 users?"). Checks dependencies and that the MVP covers the core job end to end. | Scope reduced to the MVP, `backlog.md` with the rest |
| 3 | [`propose-tech-stack`](skills/propose-tech-stack/SKILL.md) | Asks about maintainability (team, skills, lifespan, ops), budget and user load. Compares 2–3 stack options and avoids over-engineering. Ties every choice to a requirement. | `tech-stack.md` |
| 4 | [`project-conventions`](skills/project-conventions/SKILL.md) | Researches official and community conventions for each language and framework in the stack (e.g. PEP 8 and Ruff for Python): formatting, naming, folder structure, testing, git workflow. Maps each rule to a tool setting. On an existing codebase it documents what's actually there. | `project-conventions.md` |
| 5 | [`implementation-plan-openspec`](skills/implementation-plan-openspec/SKILL.md) | Breaks the MVP into small, ordered [OpenSpec](https://github.com/Fission-AI/OpenSpec) change proposals. **Greenfield** mode applies YAGNI and starts with a walking skeleton. **Brownfield** mode maps the existing code first and never proposes removing code unless you ask. | `implementation-plan.md`, `openspec/changes/<id>/` |
| 6 | [`implement-tdd-openspec`](skills/implement-tdd-openspec/SKILL.md) | Implements one OpenSpec change with strict red → green → refactor, following the conventions. Maps each scenario to a test, never weakens a test to make it pass, checks the result against the proposal, has it adversarially reviewed (skill 7), fixes accepted findings test-first, then archives the change. | Code + tests, archived change |
| 7 | [`adversarial-review`](skills/adversarial-review/SKILL.md) | Read-only review in a **clean context** of everything since the branch left `main` (or a given ref/change-id). Checks spec coverage both ways, test integrity, correctness, security/LGPD, tech stack, conventions and folder structure. Tries to refute each finding before reporting it. Every finding needs a location, a cited rule and a failure scenario. Reports by severity (Blocker / Major / Minor / Nit / Question) with a proposed fix and why it matters. Never edits code. Also usable on its own. | `reviews/<change>-<date>.md` with a verdict |

**Shared principles:** the skills propose and you decide. Nothing is applied without your confirmation. Content is never silently dropped, and every decision goes into a `## Decisions log` in the scope. Output follows the language of your scope (e.g. Portuguese), while OpenSpec keywords stay in English.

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
Each run implements one change test-first and checks it against the proposal. It then calls `adversarial-review` in a fresh context. Say the review finds that a new endpoint logs the patient's CPF (Blocker) and that one scenario has no test (Major). You accept both, the fixes are made test-first, and a re-review checks only those findings and the new diff. Then it asks before archiving and tells you which change is next.

You can also run the review on its own, on any branch:

```text
> /adversarial-review            # everything since the branch left main
> /adversarial-review HEAD~3     # or a ref, a commit range, or a change-id
```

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

- **OpenSpec** (for skills 5 and 6): install the [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec) and run `openspec init` in your project. Without it, the skills write the standard OpenSpec layout by hand and validate it manually. If your project has `openspec/AGENTS.md`, the skills follow it over their own templates, so they adapt to your OpenSpec version.
- **Web search** helps skills 3 and 4 check current versions, pricing and style guides. Without it, they mark facts as `(verify)`.
- **Questions:** the skills use structured multiple-choice questions where the agent supports them (e.g. `AskUserQuestion` in Claude Code), and plain numbered questions elsewhere.
- Skills 1–4 work with any stack; skills 5–6 assume an OpenSpec workflow. Skill 7 works on any git repo and uses whichever standards files exist.
- **Clean context for reviews:** in Claude Code, `adversarial-review` runs as a forked subagent (`context: fork`) without your conversation history, with editing tools disabled. Other agents ignore those frontmatter fields, so run it in a fresh subagent or a new session.

## Repository layout

```
.claude-plugin/
  plugin.json          # Claude Code plugin manifest
  marketplace.json     # lets the repo act as its own marketplace
skills/
  <skill-name>/SKILL.md
install.sh             # symlink/copy installer for all four agents
```

## Contributing

Issues and pull requests are welcome. Keep each skill self-contained in its own folder, with `name` matching the folder name (lowercase, hyphens) and a `description` under 1024 characters.

## License

[MIT](LICENSE)
