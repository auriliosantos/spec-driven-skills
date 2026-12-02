---
name: propose-tech-stack
description: "Analyse a project scope, ask about maintainability, budget, user volume and other requirements, then propose a justified tech-stack.md."
---

# Propose a tech stack

Turn a project scope plus the user's real constraints into a justified tech stack proposal. The aim is the stack that fits *this* team, budget and load, not the trendiest or most scalable one.

**Input:** path to the scope markdown file (argument). If none is given, look for `SCOPE.md`, `scope.md`, `docs/scope*.md`, `PROJECT.md`; if several or none match, ask.

**Output:** `tech-stack.md` next to the scope file, plus a one-line link and a Decisions log entry in the scope.

## Core rules
- **Fit over fashion.** Prefer boring, well-supported technology the team already knows, unless a requirement clearly justifies something else.
- **Every choice traces to a requirement.** If you can't name the requirement a component serves, drop it.
- **The user decides.** Present options with trade-offs and a recommendation; finalize only after they confirm.
- **Verify facts that change.** Versions, pricing, free-tier limits and end-of-life dates go stale. Check them with web search when available; otherwise mark them `(verify)`.

> **Asking questions:** where this file says AskUserQuestion, use your agent's structured question tool if it has one (AskUserQuestion in Claude Code); otherwise ask in plain text, numbered, with the recommended option first.

## Workflow

### 1. Read the context
- Read the scope file in full. Also read `agreed_terms.md`, `backlog.md` and any `## MVP` section if they exist. Design for the MVP, and check the backlog so the stack doesn't block likely next features.
- If the folder is already a codebase (package.json, pyproject.toml, pom.xml, Dockerfile, IaC), inventory what's in use. An existing stack is a strong default.
- If `tech-stack.md` already exists, this is a revision. Read it, and keep confirmed decisions unless a new requirement contradicts them.

### 2. Derive requirements from the scope
List what the scope already implies, each with its source section:
- **Clients:** web, mobile (native or PWA), desktop, offline use, kiosk
- **Data:** shape (relational, documents, files, time series), volume, retention
- **Sensitivity and compliance:** personal or health data, LGPD/GDPR/HIPAA, audit trail, data residency, encryption
- **Integrations:** external APIs, SSO/identity provider, payments, legacy systems, message queues, HL7/FHIR and similar standards
- **Special capabilities:** real-time, background jobs, search, notifications, file processing, AI/ML
- **Availability:** business hours vs 24/7, tolerance for downtime

Show this list briefly and note the gaps you'll ask about.

### 3. Ask the questions
Use AskUserQuestion, up to 4 questions per call, 2–4 options each, with your recommended or most likely option first. Phrase options concretely, for example "Up to 100 users, mostly business hours" rather than "small". Skip anything the scope already answers. Usually 2–3 rounds are enough.

**Maintainability (ask first; it usually decides the most)**
- Who builds it, and who maintains it after launch? (solo dev, small team, outsourced, internal IT)
- Which languages and frameworks does the team already know well?
- How long must it live? (prototype or pilot, 1–2 years, 5+ years)
- Is there an organizational standard or mandated stack, cloud, or on-prem requirement?
- Who runs operations? (nobody, so fully managed; a sysadmin; a DevOps team)

**Budget**
- Monthly hosting and infrastructure ceiling (for example free tier only, under US$50, under US$500, enterprise contract)
- Paid licenses or SaaS: allowed, or open source only?
- Is development time or running cost the tighter constraint?

**Users and load**
- Total users at launch, and expected in 12 months
- Peak concurrent users, and the usage pattern (steady, business hours, spiky events)
- Who the users are and where (internal staff on a LAN, public internet, one country or global)
- Any performance expectations stated in the scope (response time, batch windows)

**Other gaps from step 2** (only if unanswered): offline needs, compliance hosting rules, identity provider, required integrations.

After the answers, restate the key constraints in 5–8 lines and get a quick confirmation.

### 4. Design options
- Build **2–3 coherent stack options**, for example "lean and managed", "team's familiar stack" and "enterprise / on-prem". Each covers every layer:
  - Frontend / clients
  - Backend / API (language, framework, architecture style; default to a modular monolith unless there's a clear reason not to)
  - Data (primary database, cache, file storage, search if needed)
  - Auth and identity
  - Hosting and infrastructure (managed PaaS vs containers vs VMs vs on-prem)
  - CI/CD, IaC
  - Observability (logs, metrics, errors, uptime)
  - Security and compliance controls (secrets, encryption, backups, audit)
  - Special capabilities from step 2 (jobs, real-time, AI, integrations)
- Compare them in one table: fit to team skills, monthly cost estimate, ops effort, scalability headroom versus actual need, lock-in, compliance fit, and main risk.
- Recommend one option and explain why in 3–5 bullets that reference the user's answers.
- Avoid over-engineering: no microservices, Kubernetes, multi-region or event sourcing unless the load, team or compliance answers actually call for them. If you suggest something heavier than needed, say what would trigger it.

Present the comparison and ask the user to choose an option, or to adjust individual layers.

### 5. Write `tech-stack.md`

```markdown
# Tech Stack — <Project name>

> Proposed <YYYY-MM-DD>. Source: <scope file>. Status: proposed | agreed

## Context and constraints
- Team and maintenance: ...
- Budget: ...
- Users and load: launch ..., 12 months ..., peak concurrent ...
- Compliance and data: ...
- Key requirements: ... (with scope references)

## Stack overview
| Layer | Choice | Version (verify) | Why (requirement) |
|---|---|---|---|

<optional simple architecture diagram in Mermaid>

## Decisions
### D1 — <Layer>: <Choice>
- **Requirement served:** ...
- **Alternatives considered:** X (rejected because ...), Y (...)
- **Trade-offs accepted:** ...
- **Revisit when:** <trigger, e.g. "more than 5k concurrent users" or "team grows past 6 devs">

## Estimated monthly cost
| Item | Launch | 12 months | Notes |
|---|---|---|---|
> Estimates as of <date>; verify current pricing.

## Security and compliance
- Data protection, encryption, backups, audit, access control, residency

## Risks and mitigations
| Risk | Impact | Mitigation |

## Options not chosen
<short summary of the other options and why they lost>

## Open questions
- ...
```

If the user confirmed the choice, set Status to `agreed`; otherwise leave it as `proposed`.

### 6. Link from the scope
- Add `Tech stack: see [tech-stack.md](tech-stack.md)` near the top of the scope file.
- Add a dated `## Decisions log` entry: `- <YYYY-MM-DD> — Tech stack proposed/agreed: <one-line summary>`.
- Don't rewrite other parts of the scope. If you spotted a requirement conflict (for example the scope says offline but the budget rules out native mobile), list it under Open questions and tell the user.

### 7. Report
Finish briefly with: the recommended stack in one sentence, estimated monthly cost at launch, the top 2 risks, open questions, and the files changed.

## Guardrails
- Don't invent numbers. If the user doesn't know their load or budget, give a range with explicit assumptions and mark it.
- Prefer managed services when nobody owns operations; prefer the organization's standard when one exists, even if you'd pick differently.
- Health, finance or other regulated data: put compliance-driven choices (hosting region, encryption, audit logs, backups) in the stack explicitly, not as afterthoughts.
- Keep the user's language. If the scope is in Portuguese, write questions and `tech-stack.md` in Portuguese.
