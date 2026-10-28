---
name: check-apis
description: >
  Call every external API this project uses, once, and report whether each one
  answered and what it sent back. Trigger when the student says "check the
  APIs", "is the API still working", "does my key work", "get a response for
  the PRD", "why is the API page empty", or explicit /check-apis.
---

# check-apis

This skill is the project's worked example of the **DOE framework** —
[`docs/doe-framework.md`](../../../docs/doe-framework.md). Read that first if
the student asks how a skill works.

| Layer | Here |
|---|---|
| **Directive** | This file: when to run, the rules, what the script does |
| **Orchestration** | Claude Code: decides to run it, reads its output, explains it |
| **Execution** | `scripts/check_apis.py`: makes the calls and prints JSON. It does not reason |

## Where the list of APIs lives

In [`apis.json`](apis.json), not in the script. One entry per API in
`prd.md` section 8:

```json
{ "name": "OMDb", "url": "https://www.omdbapi.com/?t=Inception&apikey={OMDB_API_KEY}" }
```

A key is written as `{ENV_VAR_NAME}`, the same name used in `.env`,
`.env.example` and README's Configuration table. For an API that wants the key
in a header, add `"headers": {"X-Api-Key": "{NEWS_API_KEY}"}`.

The template ships with **Open-Meteo**, which needs no key, so the skill works
before the team has chosen anything. When the team adds their own APIs, replace
it — unless Open-Meteo is one of theirs.

## Running it

```bash
python .claude/skills/check-apis/scripts/check_apis.py              # all of them
python .claude/skills/check-apis/scripts/check_apis.py --name OMDb  # one
```

The venv must be active. It prints one JSON object per API: `ok`, `status`,
`ms`, and a trimmed `response` — 3 items per list, 200 characters per string —
which is the right size for the "Proof each one answers" block in `prd.md`.

| Exit | Meaning |
|---|---|
| 0 | Every API answered with a 2xx |
| 1 | At least one did not. Its entry says what came back |
| 2 | `apis.json` is missing or empty, or a key named in it is not in `.env` |

## Rules

- **Read-only.** One GET per API, nothing written. That is why there is no
  `--confirm` flag; a script that changed something would have one.
- **Never a key's value.** The script fills keys in from `.env` and replaces
  them with `***` if an API echoes one back. Do not work around that, do not
  read `.env`, and never ask the student to paste a key. A missing key is
  reported by **name** — tell them to add it to `.env` themselves.
- **No silent fallback.** A missing key stops the run with the variable's name.
  Do not substitute a made-up value or skip that API.
- **Explain what came back** in a sentence or two: which fields the app will
  use, and whether the response matches what `prd.md` section 8 planned for.
  Reading the output is the student's learning, not the script's.
- **Testing the live app is separate.** This proves the API answers from the
  student's laptop. Whether the deployed app has the key is `config:keys` on
  iscs2, as in `CLAUDE.md`.

## Lessons learned

_Add a line here when something about an API surprises you — a rate limit, a
field that is sometimes missing, a key that takes an hour to activate. That is
how a directive improves over time._
