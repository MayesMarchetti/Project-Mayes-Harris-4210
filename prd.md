# Product Requirements Document — _TODO: your app's name_

> **This document is LOCKED when Phase 1 passes.** It is the contract: what you
> said you would build, for whom, and how you would know it worked. Sections 1–9
> are never edited after that to match what you actually built.
>
> When the plan and the work diverge — and they will — the divergence goes in
> the **issues and milestones**, and a dated line in **Scope changes** at the
> bottom of this file. That is what makes the comparison possible at the end:
> *this is what we said, this is what we shipped, here is the difference and why.*
>
> If the whole project turns out to be wrong, that is a new Phase 1, not an
> edited PRD. Talk to your instructor early.

| | |
|---|---|
| **Team** | _TODO: Partner A (CBIS 4210 / 5210)_ · _TODO: Partner B (CBIS 4210 / 5210)_ |
| **Phase 1 passed (PRD locked)** | _TODO: date, filled in once it passes_ |

**Replace every _TODO_ below.** A grader checks that this file is about *your*
problem. A PRD that still reads like the template, or like an app idea with no
owner, does not count. Use AI to help you think and to tighten wording; you
decide what it says, and you will be asked to explain any line of it.

---

## 1. The Problem

_TODO: Specific enough that someone could disagree with your description of it.
Not an app idea — a problem somebody actually has._

## 2. Who Has It

_TODO: A named person, group, club, team, office or business. Not "users", not
"students". You are allowed to be the person who has it — say so if you are._

## 3. What They Do Today

_TODO: The current solution — a spreadsheet, a group chat, a whiteboard,
somebody's memory — and exactly why it is not good enough._

## 4. Success Test

_TODO: One concrete test of whether the application helped. Not "users are
happy". Something like: "a captain can submit a roster from their phone in under
two minutes, and the office never retypes it."_

## 5. Target Users

_TODO: Each kind of person who will use it, and what each one needs from it.
Which of them signs in, and what each is allowed to do._

## 6. Scope: Core and Nice-to-have

**Core** is what the application *is* — without these the problem is not
solved, and every one has to ship. **Nice-to-have** is what makes it good; it
lifts the Quality score and is not required to pass. Aim for 5–7 Core
features.

Every Core feature needs at least one **Done when**: a sentence a *person* can
check by using the live app. Not "the code works", not "the route returns 200".

### Core

| # | Feature | Owner | Done when |
|---|---|---|---|
| C1 | _TODO: e.g. Captains submit a roster_ | _TODO_ | _TODO: e.g. a captain can add 8 players and save, and the office sees all 8 on the roster page_ |
| C2 | _TODO_ | _TODO_ | _TODO_ |
| C3 | _TODO_ | _TODO_ | _TODO_ |
| C4 | _TODO_ | _TODO_ | _TODO_ |
| C5 | _TODO_ | _TODO_ | _TODO_ |

### Nice-to-have

| # | Feature | Owner |
|---|---|---|
| N1 | _TODO_ | _TODO_ |
| N2 | _TODO_ | _TODO_ |

Every row here becomes at least one GitHub issue, in the **Core** or
**Nice-to-have** milestone to match.

## 7. Who Owns What

Each of you owns a named component — blueprints, routes, tables or
integrations — divided so you are rarely in the same file. You will each
describe your own component on every submission, and explain it in the code
walkthrough.

| Partner | Owns |
|---|---|
| _TODO_ | _TODO: e.g. `blueprints/teams.py`, `templates/teams/`, the teams and players tables, the weather integration_ |
| _TODO_ | _TODO_ |
| **Shared** | _TODO: e.g. `app.py`, `templates/base.html`, `database/schema.sql` — changed only through a reviewed pull request_ |

## 8. Data and APIs

**Database:** at least 6 related tables, designed for this problem. The full
design and the reasoning behind it are in
[`database/schema.md`](database/schema.md); the diagram is under
[`database/diagram/`](database/diagram/). In one paragraph here: _TODO: what the
main tables are and how they relate._

**External APIs:** at least two, and they have to work *together* to make the
application better at solving this problem — not two unrelated widgets.

| API | What you get from it | Key? Env var name (never the value) | When it fails or rate-limits | Table that caches it |
|---|---|---|---|---|
| _TODO_ | _TODO_ | _TODO: e.g. none / `OMDB_API_KEY`_ | _TODO_ | _TODO_ |
| _TODO_ | _TODO_ | _TODO_ | _TODO_ | _TODO_ |

**How the two work together:** _TODO._

**Proof each one answers.** Call it before designing around it, and paste a
trimmed response. An API you have not called is a risk, not a plan.

<details><summary>_TODO: API 1_ response</summary>

```json
_TODO: paste a trimmed response — with any key removed from the URL_
```

</details>

<details><summary>_TODO: API 2_ response</summary>

```json
_TODO_
```

</details>

## 9. Non-Functional Requirements

_TODO: Security (passwords hashed, protected routes, secrets only in
environment variables), behaviour when an API is down or the input is bad,
design and accessibility (usable on a phone?), and constraints such as the class
server's memory limit._

---

## CBIS 5210 only: Graduate Technical Challenge

**CBIS 4210-only teams delete this section.** If either partner is in 5210, fill
it in.

_TODO: One non-trivial technical challenge that Modules 1–7 do not cover —
caching beyond the simple API table, background or scheduled work, a third
integration, a query that needs optimising for the data volume you expect.
Say what it is, **why this project needs it** (not why it is interesting), and
how you will know whether it worked._

---

## Scope changes after Phase 1

**Append only, newest at the bottom.** The sections above stay as they were when
Phase 1 passed. Each line says what changed, why, and the issue that carries it.

| Date | Change | Why | Issue |
|---|---|---|---|
| | | | |
