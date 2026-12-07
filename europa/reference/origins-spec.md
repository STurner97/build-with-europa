<!-- Preserved from the October 2026 draft that preceded these skills. It records WHY the state
     file and the dispatcher are shaped as they are. The skills themselves are the current source
     of truth; where this document disagrees with them, they win. -->

# Spec — the build state file and the skill's scripts

**Status:** draft for review, 7 October 2026. Specification only; nothing implemented.
**Scope:** two things, specified together because they are interdependent — the state file that
makes a build resumable, and the scripts the skill ships to read and write it.
**Out of scope:** platform support and packaging (deferred, the developer's call); anything
project-specific.

## Why these are one spec

Making the state file mandatory and wanting scripts for routine tasks are the same problem seen
from two ends. A script can only report on a build if the state file has a machine-readable
header; a header is only worth imposing if something mechanical reads it. Specify one without
the other and you get either prose nothing can check, or scripts that grep prose and break the
first time somebody rewords a heading.

## What belongs where

The correction that shapes this spec: these scripts ship **with the skill**, so they may know
about the workflow and nothing else. They never know the project's stack.

| Category | Example | Lives in |
|---|---|---|
| **Workflow bookkeeping** | Scaffold a build, report status, advance a phase, validate documents | **The skill.** Deterministic given the repo state, identical in every project |
| **Project tooling** | Run the tests, build, lint, migrate | **The project.** The skill may *call* these, never contain them |
| **Judgement** | Is this a Must or a Should, is this design sound, what should we research | **The agent and the developer.** Not scriptable, and pretending otherwise produces checklist theatre |

The rule: *if the output is the same every time given the same repo state, and it is true in
every project, it belongs in the skill's scripts.*

This is why the skill must not ship a `test` wrapper. How to run tests is a fact about the
project, discovered during Design and recorded in the design document. The skill reads that
record; it does not own it.

---

# Part 1 — The state file

## 1.1 Rules

| | |
|---|---|
| **Path** | `Builds/<NN>-<slug>/0-build.md` |
| **Mandatory** | Yes. It is the **first** file the skill creates, before any phase document and before any requirements conversation |
| **Named `0-`** | So it sorts above every phase document. The name is the instruction |
| **One per build** | Never one per project. A project has many builds in flight |
| **First read** | On resuming anything, the agent reads this file before any other file in the build |

A build is resumable when this file alone answers: what phase, what is next, what is unresolved.
If it cannot, it is wrong.

## 1.2 Front matter

Flat `key: value` pairs between `---` fences. Deliberately **not** YAML:

- No nesting, no block syntax, no quoting rules to get wrong.
- Lists are comma-separated on one line.
- Parsable with `awk` in three lines, so the scripts carry no dependency.

```markdown
---
build: 01-save-management
phase: 2-design
status: awaiting-review
size: standard
gate: design approved, including the revised MoSCoW
next: the developer reviews the M4 split and the M8 tie-breaker
blocked_on: O1
updated: 2026-10-07
---
```

### Fields

| Key | Required | Vocabulary | Notes |
|---|---|---|---|
| `build` | yes | `<NN>-<slug>` | Must equal the directory name |
| `phase` | yes | closed, below | The phase in progress, not the last completed |
| `status` | yes | `in-progress`, `awaiting-review`, `blocked`, `signed-off`, `abandoned` | |
| `size` | yes | `small`, `standard` | Drives the size gate, §1.4 |
| `gate` | yes | free text | The condition for leaving this phase. Must be non-empty — a phase with no exit condition is how builds stall |
| `next` | yes | free text | One sentence, the immediate next action. The single most valuable line in the file |
| `blocked_on` | no | comma-separated open-question ids | Each must exist in the body's open questions |
| `updated` | yes | `YYYY-MM-DD` | Rewritten by any script that touches the file |

**Phase vocabulary:** `1-requirements`, `2-design`, `3-implementation`, `4-acceptance`,
`5-signoff`, `6-deployment`.

### Why `next` is required

It is the field that makes the promise in the workflow's opening real. "Phase 2, in progress"
tells a returning developer nothing they could not infer. "The developer reviews the M4 split" tells
them where to put their hands.

## 1.3 Body

Prose, for humans, below the front matter:

1. **What this build is** — one paragraph.
2. **Why it is this build** — what it unblocks, or why now.
3. **What changed during the build** — decisions that moved the shape of the work, so a
   returning reader is not surprised by the documents.
4. **Open questions** — a table of `O<n>`, the question, and its status.
5. **Notes for whoever picks this up.**

### Removed by this spec: the phase log table

An earlier draft kept a hand-maintained table of phases and their statuses. It is **duplicate
state** — front matter plus which documents exist already encodes it, and the two will diverge.
`status` renders it on demand instead.

Rule, generally: the state file records what cannot be derived. Everything derivable is derived.

## 1.4 The size gate

`size: small` means the build is one document: `0-build.md` and nothing else. No phase
documents, no MoSCoW table, and `check` does not ask for them.

This exists because the full workflow produced ~33 KB of documentation across three files
before a line of code. For the save-management build that is clearly worth it. For adding a
null check it is absurd, and a workflow that cannot tell the difference gets abandoned by the
people it is meant to help.

Who decides: the developer, at `new` time, and the agent must ask rather than assume.
Promotion from `small` to `standard` mid-build is allowed; demotion is not.

---

# Part 2 — The scripts

## 2.1 Shape

One dispatcher, subcommands:

```
scripts/build <subcommand> [args]
```

One path for SKILL.md to name, and the dispatcher resolves its own directory so templates
beside it are found wherever the skill is installed. Internally each subcommand is its own
file, so they stay readable and testable.

Templates live at `templates/0-build.md`, `templates/1-requirements.md`, and so on, beside the
scripts.

## 2.2 Contracts

Every subcommand:

1. **Prints what it changed**, one line per change, so the agent learns the result without
   re-reading files.
2. **Is idempotent.** Running it twice is running it once.
3. **Exits** `0` success, `1` validation failure, `2` usage error.
4. **Touches only front matter.** Prose is the developer's and the agent's. The sole exception
   is `evidence`, which appends.
5. **Never invents content.** A script that writes requirements is a worse agent, not a better
   script.

## 2.3 Subcommands

### `new <slug> [--small]`

Allocates the next build number, creates `Builds/<NN>-<slug>/0-build.md` from the template with
`phase: 1-requirements`, `status: in-progress`, `updated` today.

Refuses if the slug already exists. Prints the created path.

### `status [build]`

The resume question, answered in one call. Reads front matter across all builds:

```
BUILD                 PHASE             STATUS           BLOCKED  NEXT
01-save-management    2-design          awaiting-review  O1       developer reviews the M4 split
02-web-panel          1-requirements    blocked          O7       Waiting on build 01 sign-off
```

With a build named, prints that build's full front matter plus which phase documents exist.
Read-only. This is the command the agent runs first on resuming anything.

### `phase <name>`

Advances to a phase: creates its document from the template if absent, updates `phase` and
`updated`, and resets `status` to `in-progress`.

Refuses to advance while `status: blocked`, and refuses to skip a phase unless `--force` is
given — both are how scope creep and half-finished phases get normalised.

Does **not** advance automatically on `check` passing. Leaving a phase is a developer's decision.

### `check`

The enforcement point, and the reason the rest of this is worth building. Validates:

| # | Check |
|---|---|
| 1 | Front matter present; required keys present; values within vocabulary |
| 2 | `build` matches the directory name |
| 3 | `updated` is a valid date, not in the future |
| 4 | `gate` and `next` are non-empty |
| 5 | Every phase up to and including `phase` has its document (skipped when `size: small`) |
| 6 | Requirements: every item has a unique id and a MoSCoW priority |
| 7 | Requirements: a **Won't have** section exists and is non-empty |
| 8 | Design: every Must id from the requirements appears somewhere in it |
| 9 | Design: at least one evidence block exists |
| 10 | Every `O<n>` referenced in any document appears in the state file's open questions, and every `blocked_on` id exists |
| 11 | No `TODO` or `TBD` in a document belonging to a signed-off phase |
| 12 | `status: signed-off` has a matching git tag |

Exit non-zero on any failure, with the failures named. Usable in CI and as a Claude Code `Stop`
hook, so a turn cannot end with the bookkeeping out of sync.

**Honest cost:** checks 6, 8 and 10 are text matching, and text matching is brittle. The price
of mechanical checking is format discipline in the documents — requirement rows must start
`| M1 |`, open questions must be `O<n>`. That constraint is real and should be stated in
SKILL.md rather than discovered.

Checks 7 and 9 are the two worth most: 7 is the only mechanical resistance to scope creep in
the whole workflow, and 9 is the only thing making the research-evidence rule more than a
hope.

### `evidence <command...>`

Runs the command and appends it with its output, verbatim, to the current phase document:

````markdown
```console
$ javap -p -cp run/game.jar ...SettingsGD | grep AUTOSAVE
  public int TURNS_BETWEEN_AUTOSAVEX;
```
````

This mechanises *"any claim about a system you don't control must quote the command and output
that prove it."* Without it the rule depends on an agent choosing to paste accurately from
memory, which is exactly the failure the rule exists to prevent. With it, quoting evidence is
the path of least resistance, and `check` 9 can require it.

Records the exit status when non-zero — a command that failed is evidence too, and an agent
quietly retrying until something passes is the behaviour to design against.

### `signoff`

Runs `check`, requires a clean working tree, creates the tag, sets `status: signed-off`.

Tag format: `build/<NN>-<slug>` — namespaced so build tags never collide with release
versioning.

Refuses on any `check` failure. This is what makes "the documents match what was built"
structural instead of aspirational.

---

# Open questions

| # | Question |
|---|---|
| Q1 | Platform support and packaging — deferred, to be specified separately. It decides implementation language, and `check`'s text matching is the part most sensitive to that choice |
| Q2 | Does `Builds/` belong at the repository root, and is it committed? Committed is assumed throughout — `signoff` tags it and `check` runs in CI — but a team may not want process documents in the application repo |
| Q3 | Is `small` the right second size, or is a third tier needed? Two is proposed on the grounds that a gate nobody understands is a gate nobody uses |
| Q4 | Should `check` run automatically as a `Stop` hook, or only on request? Automatic is the enforcement; it also means a failing check blocks turns, which will be annoying before it is useful |
| Q5 | The workflow now mandates TDD unconditionally. Nothing here checks for tests, because what a test *is* varies by project. Should `check` require the design document to name a test command, as the weakest project-agnostic version of that? |
