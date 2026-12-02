---
name: scope-ubiquitous-language
description: "Review a project scope markdown file: build agreed_terms.md (ubiquitous language), flag vague or misaligned parts with fixes, and update the scope with agreed decisions."
---

# Scope review with Ubiquitous Language

Turn a project scope document into a shared, unambiguous vocabulary (DDD's *ubiquitous language*), surface what is too generic or internally inconsistent, and fold the decisions back into the scope.

**Input:** path to a scope markdown file (argument). If none is given, look for `SCOPE.md`, `scope.md`, `docs/scope*.md`, `PROJECT.md`; if several or none match, ask.

**Outputs (next to the scope file unless the user says otherwise):**
1. `agreed_terms.md`: the glossary
2. `scope_review.md`: improvement suggestions and their status
3. The scope file itself, updated with the agreed decisions

## Core rule

The *user* decides; you propose. Never treat a term or fix as agreed until the user has confirmed it. Anything unconfirmed stays `proposed` / `open`.

> **Asking questions:** where this file says AskUserQuestion, use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## Workflow

### 1. Prepare
- Read the whole scope file, plus any files it links to that define the domain (ADRs, specs, READMEs).
- If `agreed_terms.md` or `scope_review.md` already exist, read them. This is a **re-run**: keep agreed entries, never silently overwrite them, and flag any new conflict with them.
- If the folder is a git repo, check `git status`; if the scope file has uncommitted changes, tell the user before editing.

### 2. Extract candidate terms
Collect domain language, not technical jargon:
- **Nouns**: entities, roles/actors, documents, value objects (e.g. Patient, Request, Approver)
- **Verbs/events**: business actions and things that happen (submit, approve, *RequestApproved*)
- **States/statuses** and the transitions between them
- **Rules/policies** that use a specific word with a specific meaning

For each candidate, record every place it appears (section heading + short excerpt).

### 3. Analyse
Find and classify problems:

**Language problems**
- *Synonyms*: different words for the same concept ("client" / "customer" / "user")
- *Homonyms*: one word with different meanings in different sections ("order" = purchase vs. sort order)
- *Undefined*: domain terms used but never explained
- *Overloaded*: one term covering concepts that should be separate
- *Context boundaries*: the same word legitimately meaning different things in different subdomains. Propose a bounded context rather than forcing one definition.

**Too generic** (no testable meaning)
- Vague qualities: "fast", "secure", "user-friendly", "scalable", "robust"
- Vague verbs: "manage", "handle", "process", "support", "integrate with"
- Open lists: "etc.", "and so on", "among others"
- Missing actor, trigger, or outcome ("reports are generated": by whom, when, for whom?)
- Goals with no success criterion

For each, propose a concrete rewrite: a measurable criterion, a named actor, or an explicit list. Mark any number you invent as a placeholder for the user to confirm.

**Internal misalignments**
- Contradictions between sections (in-scope feature also listed out-of-scope; deadline vs. phase plan)
- Goals with no feature serving them, or features serving no stated goal
- Inconsistent numbers, roles, permissions, or states
- Assumptions in one section that another section breaks

For each, state both sides with locations and propose 1–3 resolutions, putting your recommendation first.

### 4. Agree with the user
- Show a short summary first: number of terms, synonym/homonym clusters, generic items, misalignments.
- Resolve items in batches with AskUserQuestion (up to 4 questions per call; recommended option first and marked). Order: misalignments → synonym/homonym clusters (pick the canonical term) → undefined terms → generic statements.
- For low-risk items (obvious typos-level synonyms), offer to accept all recommendations at once.
- If the user is not available, or tells you to just decide, apply nothing to the scope. Write everything as `proposed` / `open` and say so.

### 5. Write `agreed_terms.md`

```markdown
# Agreed Terms — <Project name>

> Ubiquitous language for <project>. Source: <scope file>. Last reviewed: <YYYY-MM-DD>.
> Use these terms exactly in docs, code, tickets and conversation.

## <Bounded context / subdomain>   <!-- omit grouping if only one context -->

| Term | Definition | Avoid (synonyms) | Example | Related | Status |
|---|---|---|---|---|---|
| Request | A patient's formal ask for X, created by a Clerk… | order, ticket | "Clerk submits a Request" | Approver, RequestStatus | agreed |

### States: <Entity>
`Draft → Submitted → Approved | Rejected` (with who triggers each transition)

## Proposed (not yet agreed)
| Term | Proposed definition | Open question |
```

Rules: definitions are 1–3 sentences in domain language; do not use the term itself to define it; alphabetical within each context; code identifiers can go in an optional column if the project uses them.

### 6. Write `scope_review.md`

```markdown
# Scope Review — <date>

## Summary
<counts and the 3 most important findings>

## Misalignments
### M1 — <title>
- **Where:** §Goals ("…") vs §Out of scope ("…")
- **Problem:** …
- **Proposed fix:** …
- **Status:** accepted | rejected | open — <decision, if any>

## Too generic
### G1 — "<original text>" (§Section)
- **Why it's a problem:** …
- **Proposed rewrite:** …
- **Status:** …

## Language issues
### L1 — synonyms: client / customer / user → **Customer**
- **Status:** …
```

On re-runs, keep earlier items and update their status. Do not renumber.

### 7. Update the scope file
Apply **only accepted** decisions:
- Replace rejected synonyms with the canonical term, but leave code blocks, quotes and proper names alone.
- Apply accepted rewrites and resolutions in place, keeping the document's structure and voice.
- Add a link near the top: `Terminology: see [agreed_terms.md](agreed_terms.md)`.
- Add or extend a `## Decisions log` section at the end: `- <YYYY-MM-DD> — <decision> (ref: M1)`.
- Do not touch open or rejected items. Do not rewrite sections that have no findings.

### 8. Report
Finish briefly with:
- Files created or changed
- Counts: agreed terms, accepted / rejected / open suggestions
- The open items that most need a decision next
- A short summary of what changed in the scope file (or show `git diff --stat` if in a repo)

## Guardrails
- Don't invent domain facts. If the scope doesn't say it, ask, or mark it as a placeholder.
- Keep the user's language. If the scope is in Portuguese, write both output files in Portuguese, keeping these templates' structure with translated headings.
- Large scopes (over ~15 pages): work section by section and confirm terms as you go, so the user isn't buried in questions at the end.
