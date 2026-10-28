# The DOE framework

How to get reliable work out of an AI assistant: give it written instructions,
let it decide what to do, and have **scripts** do the actual work. DOE stands
for **Directive, Orchestration, Execution**. It comes from Nick Saraev, and it
is how this course's own grading tools are built.

This page is a reference. Building a skill of your own is optional and not
graded on its own — but the habits below make everything you do with Claude
Code more dependable, including the parts that are graded.

## The three layers

| Layer | What it is | In Claude Code |
|---|---|---|
| **Directive** | The instructions: when to do this, the rules, which scripts exist | A `SKILL.md` file — or `CLAUDE.md` for the whole project |
| **Orchestration** | The decision-maker: reads the instructions, works out what you asked for, picks the script, reads the result | Claude Code |
| **Execution** | The deterministic work: database queries, API calls, maths, checking files | `scripts/*.py` |

**The orchestrator doesn't execute. The scripts don't reason.** That separation
is the whole point.

## Why bother

An AI model is probabilistic. Say it gets each step right 90% of the time. Ask
it to do five steps in a row by itself and the odds that all five are right are

> 0.9 × 0.9 × 0.9 × 0.9 × 0.9 = 0.9⁵ ≈ **59%**

Move those five steps into a script and the script does the same thing every
time. The AI makes one decision — *which script, with which options* — instead
of five, and you can read and test the script.

You already know the other half of this from the project: `CLAUDE.md` is a
directive for the whole repository. A skill is a directive for one job.

## What a skill looks like

```
.claude/
  skills/
    check-apis/
      SKILL.md          the directive
      apis.json         the data the script runs on
      scripts/
        check_apis.py   the execution
```

`SKILL.md` starts with a short header that tells Claude Code **when** to use
it:

```yaml
---
name: check-apis
description: >
  Call every external API this project uses and report what came back.
  Trigger when the student says "check the APIs", "does my key work",
  or /check-apis.
---
```

The `description` is a trigger, not a slogan. Write the phrases a person would
actually say. Under the header: the rules, the scripts and what each one does,
and a **Lessons learned** list that grows as things go wrong.

This repository ships one working example,
[`.claude/skills/check-apis/`](../.claude/skills/check-apis/SKILL.md). Ask
Claude Code to "check the APIs" and watch it read the directive, run the
script and explain the JSON that comes back. Then open the three files and see
which layer did what.

## Four habits that make it work

1. **A script that changes something does nothing unless told to.** Run without
   a flag, it prints what it *would* do. `--confirm` makes it act. A read-only
   script, like `check_apis.py`, needs no flag.
2. **No silent fallbacks.** When something is missing — a key, a file, a
   setting — fail loudly and say exactly what is missing. A made-up default
   looks identical to the real thing until it is too late.
3. **Rules that can change live in data, not code.** The list of APIs is in
   `apis.json`, so adding one is a data edit, not a code change. In your app,
   the same idea: a category list or a price belongs in a table, not
   hard-coded in a route.
4. **Scripts print JSON or tables, not sentences.** Claude can read both, you
   can read both, and you can tell exactly what the script said.

## When a skill is worth writing in this project

When the same careful, step-by-step job comes up again and again, and getting
it wrong is costly. For example:

- checking that every API still answers (the example)
- loading `schema.sql` and `seed_data.sql` into a fresh database in the right
  order and counting the rows that arrived
- checking that `schema.sql`, `schema.md` and the diagram still agree

**Not** for git, GitHub or Dokku steps — creating the repository, adding
collaborators, `apps:create`, pushing. You are learning those by doing them,
one command at a time, with Claude explaining each. A skill that ran them for
you would hide exactly what you are meant to see.

If you write one, put a line in `CLAUDE.md` and `README.md` saying it exists,
like any other part of the project.
