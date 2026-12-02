---
name: define-mvp
description: "Define a project's MVP from its scope file: ask scenario-based questions to prioritize features, keep MVP features in the scope, and move the rest to backlog.md."
---

# Define the MVP

Help the user cut a project scope down to a Minimum Viable Product. Concrete scenarios drive the prioritization, so the user isn't asked to rank features in the abstract. At the end the scope file holds only the MVP, and every other feature is in `backlog.md` with nothing lost.

**Input:** path to the scope markdown file (argument). If none is given, look for `SCOPE.md`, `scope.md`, `docs/scope*.md`, `PROJECT.md`; if several or none match, ask.

**Outputs:**
1. The scope file, updated so its feature content is the MVP only
2. `backlog.md` next to it, holding every feature not in the MVP

## Core rules
- **The user decides.** You propose, frame scenarios and recommend; the classification is theirs.
- **Nothing is lost.** Each feature removed from the scope goes to `backlog.md` with its full original text.
- **Use the project's vocabulary.** If `agreed_terms.md` exists, use its canonical terms in questions and output.

> **Asking questions:** where this file says AskUserQuestion, use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## Workflow

### 1. Prepare
- Read the scope file in full. Also read `agreed_terms.md` and `scope_review.md` if they exist, and any existing `backlog.md` (on a re-run, merge into it; never overwrite it).
- If the folder is a git repo, check `git status` and warn about uncommitted changes to the scope file.

### 2. Pin down the MVP's purpose
You can't judge what's minimal without these. Pull them from the scope, and ask only for what's missing or vague (one AskUserQuestion call, with your best guess offered as an option):
- **Target user** for the first release: one primary persona, not everyone
- **Core job**: the one thing that user must be able to do end to end
- **Riskiest assumption** the MVP must test ("clinics will log X daily", "users will pay for Y")
- **Success signal**: how you'll know it worked (metric + threshold + timeframe; mark invented numbers as placeholders)
- **Constraints**: deadline, team size, budget, mandatory compliance (e.g. LGPD, accessibility, security policy)

Restate these in 4–5 lines and get a quick confirmation before continuing.

### 3. Build the feature inventory
- Break the scope into **atomic features**, each one a user-visible capability. Split bundles ("user management" → sign-up, login, roles, password reset).
- Give each an ID (`F01`, `F02`…), a one-line description, the source section, and dependencies (`F07 needs F02`).
- Mark items that are **non-negotiable** because of legal, compliance or security constraints. These are MVP by default and don't need scenario questions, though you should confirm the list.
- Show the inventory as a compact table and ask the user to confirm it, or to add, merge or split features. Don't start prioritizing until it's agreed.

### 4. Prioritize with scenarios
Ask with AskUserQuestion, up to 4 questions per call, 2–4 options each, your recommendation first and marked. Every question is a short, concrete story built on the persona, the core job and the project's own terms. Don't ask "how important is F05?".

Pick the scenario type that fits the feature:

- **Launch day without it.** "It's launch day. <Persona> opens the app to <core job>. <Feature> isn't there. What happens?"
  - They can't finish the core job → *MVP*
  - They finish it with a workaround (manual step, spreadsheet, a message to support) → *Next*
  - They don't notice → *Later*
- **Manual workaround (Wizard of Oz).** "For the first 20 users, could someone on the team do <feature> by hand (an email, a SQL query, a spreadsheet)?" Yes → usually not MVP.
- **Forced trade-off.** "Two weeks are left and only one of these fits: A or B. Which one ships?" Use this when there are too many MVP candidates or two features compete.
- **Learning value.** "If you ship without <feature>, can you still tell whether <riskiest assumption> holds?" If not → MVP.
- **Cost of adding later.** "If <feature> arrives in v2, does the data model or existing data have to change (migration, rework)?" A high retrofit cost argues for including at least the foundation now. You can split it: model now, UI later.
- **First impression and trust.** "A pilot user hits <gap> in the first week. Do they keep using it, or lose trust?" Use for reliability, error handling and data-safety features.

Pacing:
- Group closely related features into one scenario where you can. Aim for 3–6 rounds, not one question per feature.
- Features where your recommendation is obvious (pure nice-to-haves, clear blockers) can be batched: "I'd put F03, F09, F12 in *Later*. OK?"
- After each round, show a running tally: MVP / Next / Later / Won't.

### 5. Assemble and sanity-check the MVP
Classify each feature:
- **MVP**: ships in the first release
- **Next**: first candidates after MVP
- **Later**: valuable, no near-term commitment
- **Won't (for now)**: explicitly dropped, with the reason

Before finalizing, check and report:
- **Dependencies:** no MVP feature depends on a non-MVP one. If one does, ask whether to pull the dependency in or cut the dependent feature.
- **End-to-end slice:** the MVP lets the persona complete the core job start to finish (a walking skeleton, not a set of disconnected parts).
- **Learning:** the MVP can produce the success signal.
- **Size vs constraints:** if the MVP looks too big for the deadline or team, say so and run one more forced-trade-off round.
- **Compliance:** all non-negotiable items are in.

Show the final MVP list with a one-line rationale per feature and ask for an explicit go-ahead before changing any files.

### 6. Update the scope file
- Add or replace a `## MVP` section near the top:
  - Target user, core job, riskiest assumption, success signal, constraints
  - MVP features (ID, name, description, short acceptance criteria if the scope had them)
  - One line: `Features outside the MVP: see [backlog.md](backlog.md)`
- Remove the non-MVP feature descriptions from the scope body. Keep the document's structure and voice, and leave non-feature sections (context, goals, glossary links) alone.
- If a section becomes empty, leave its heading with a pointer to the backlog rather than deleting it silently.
- Add a dated entry to `## Decisions log` (create it if needed): `- <YYYY-MM-DD> — MVP defined: N features in MVP, M moved to backlog`.

### 7. Write `backlog.md`

```markdown
# Backlog — <Project name>

> Features outside the MVP. Source: <scope file>. MVP defined: <YYYY-MM-DD>.

## Next
### F07 — <Feature name>
- **Description:** <original scope text, verbatim>
- **Why not MVP:** <rationale from the user's answers>
- **Depends on:** F02
- **Revisit when:** <trigger, e.g. "more than 50 active users" or "pilot clinics ask for export">
- **Origin:** <scope section>

## Later
...

## Won't (for now)
### F15 — <Feature name>
- **Description:** ...
- **Reason dropped:** ...
```

On a re-run, keep existing items and their IDs, and add new ones. If a backlog item is promoted into the MVP, move it back into the scope and note that in the Decisions log.

### 8. Report
Finish briefly with:
- MVP in one paragraph: who, core job, N features
- Counts per bucket
- Any risks flagged (dependency gaps, size vs deadline, untestable success signal)
- Files changed, with `git diff --stat` if in a repo

## Guardrails
- Don't invent domain facts, metrics or deadlines. Ask, or mark them as placeholders.
- If the user is not available or says "just decide", write a **proposed** MVP and backlog in `mvp_proposal.md` only, and leave the scope untouched until they confirm.
- Keep the user's language. If the scope is in Portuguese, write questions, scenarios and output files in Portuguese.
- Sensitive or regulated domains (health, finance): treat data protection, audit trails and consent as compliance candidates in step 3, not as nice-to-haves.
