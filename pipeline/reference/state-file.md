# State files

Two kinds, both read first and written continuously:

- `docs/development/<version>/version.md` — the version's state, and its document: scope, builds,
  go-live, live checks.
- `docs/development/<version>/<NN>-<build-name>/0-build.md` — a build's state. Named `0-` so it
  sorts above the phase documents.

**Work is resumable when these files alone answer: which step, what is next, what is
unresolved.** If they cannot, they are wrong.

Front matter is flat `key: value` pairs between `---` fences. Deliberately **not** YAML: no
nesting, no block syntax, no quoting rules. Lists are comma-separated on one line.

## A version

```markdown
---
version: teacher-dashboard
type: standard
branch: teacher-dashboard
step: build
status: in-progress
owner: Alex Example
format: 3
signed_off:
gate: developer approves the version for go-live: …
next: scope the second build: /pipeline-requirements
updated: 2026-10-27
---
```

| Key | Vocabulary | Notes |
|---|---|---|
| `version` | lowercase words joined by hyphens | Equals the folder name. The developer's choice; `version rename` changes it until live |
| `type` | `standard`, `small` | Standard holds builds; small is worked inside this file |
| `branch` | a branch name | The branch it was started on. One version in progress per branch (C27) |
| `step` | `build`, `publish`, `live` | Building its builds; preparing its go-live; approved and going live |
| `status` | `in-progress`, `awaiting-signoff`, `blocked`, `signed-off`, `abandoned` | Of the current step |
| `signed_off` | `publish`, `live` | `publish`: approved for go-live. `live`: live, checked and tagged |
| `signed_off_by` | `<step>=<name>` | From `git config user.name` |
| `approved` | a commit | The commit approved for go-live. The developer commits the approval record and merges that commit |
| `live` | a commit | Where the version arrived in the main branch: the tag's commit |
| `owner`, `format`, `blocked_on`, `gate`, `next`, `updated` | | As for a build |

The body: *What this version is*, *Scope* (`| V1 | feature | status |`; status `planned`, the
build that has it, `done`, `moved to <version>`, or `dropped`), *Builds* (generated), *Go-live
checklist*, *Release notes*, *Live checks* (`| 01/M3 | check | what to do | result |`), *Also in
this commit*, *Rolling back*, *What went live*, *Open questions*, *Edit log*. A small version
adds *Requirements*, *Development notes* and *User acceptance testing* in place of builds.

## A build

```markdown
---
build: 02-insights-data-layer
phase: 2-design
status: awaiting-signoff
owner: Alex Example
format: 3
signed_off: 1-requirements
signed_off_by: 1-requirements=Alex Example
gate: developer approves the design and feature plan, including any revised MoSCoW
next: the developer reviews the M4 split and the M8 tie-breaker
blocked_on: O1
updated: 2026-10-27
---
```

| Key | Vocabulary | Notes |
|---|---|---|
| `build` | `<NN>-<build-name>` | Equals the folder name. Numbered by `new` within the version |
| `phase` | `1-requirements`, `2-design`, `3-development`, `4-review` | The phase in progress, not the last completed |
| `status` | `in-progress`, `awaiting-signoff`, `blocked`, `signed-off`, `abandoned` | Of the current phase. The build is finished when all four are in `signed_off` |
| `owner` | a name | From `git config user.name`. The hook leaves other owners' work to them |
| `format` | an integer | `3` is version-first. Older builds move with `pipeline format --upgrade`; a newer one is left alone (C33) |
| `signed_off`, `signed_off_by` | phases; `<phase>=<name>` | Recorded, not derived: sign-off is the developer's act |
| `accepted` | a commit | The reviewed commit, recorded by the review sign-off |
| `gate` | free text | The condition for leaving this phase. Never empty |
| `next` | free text | One sentence, the immediate next action. The most valuable line in the file |
| `blocked_on` | `O<n>`, comma-separated | Each must be in the open questions |
| `forced`, `reopened` | phases | Audit trails of `--force` and `--reopen` |
| `rolled_back` | `<commit>..<commit>` | Written by `abandon` |
| `updated` | `YYYY-MM-DD` | Rewritten by any command that touches the file |

`status: abandoned` describes the whole build (or version), stopped for good. Set only by
`pipeline abandon`.

The body: *What this build is*, *Why it is this build* (and which scope rows it takes), *What
changed during the build* (one dated line per decision, pointing at the detail), *Open
questions*, *Notes for whoever picks this up*. No phase log: `pipeline status` derives it. The
state files record what cannot be derived; everything derivable is derived.
