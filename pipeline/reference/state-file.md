# The state file

`docs/development/<NN>-<slug>/0-build.md`. One per build, never one per project — a project has
many builds in flight. Named `0-` so it sorts above every phase document; the name is the
instruction.

**A build is resumable when this file alone answers: what phase, what is next, what is
unresolved.** If it cannot, it is wrong.

## Front matter

Flat `key: value` pairs between `---` fences. Deliberately **not** YAML: no nesting, no block
syntax, no quoting rules to get wrong. Lists are comma-separated on one line.

```markdown
---
build: 01-save-management
phase: 2-design
status: awaiting-signoff
size: standard
format: 2
signed_off: 1-requirements
signed_off_by: 1-requirements=Alex Example
version: 0.2.0-alpha
stage: alpha
gate: developer approves the design and feature plan, including any revised MoSCoW
next: the developer reviews the M4 split and the M8 tie-breaker
blocked_on: O1
updated: 2026-10-07
---
```

| Key | Required | Vocabulary | Notes |
|---|---|---|---|
| `build` | yes | `<NN>-<slug>` | Must equal the folder name |
| `phase` | yes | `1-requirements`, `2-design`, `3-development`, `4-review`, `5-publish` | The phase in progress, not the last completed |
| `status` | yes | `in-progress`, `awaiting-signoff`, `blocked`, `signed-off`, `abandoned` | Describes the **current phase**, not the build |
| `size` | yes | `small`, `standard` | Drives the size gate |
| `format` | no | an integer | The template format the build was written to; absent means 1. Checks added in a later format apply only from that format on. `pipeline format --upgrade` moves a build |
| `signed_off` | no | comma-separated phases | Recorded, not derived: sign-off is the developer's act |
| `signed_off_by` | no | comma-separated `<phase>=<name>` | Written by `signoff` from `git config user.name`: which developer approved each phase, so prose never needs a name |
| `gate` | yes | free text | The condition for leaving this phase. Never empty |
| `next` | yes | free text | One sentence, the immediate next action. The most valuable line in the file |
| `blocked_on` | no | comma-separated `O<n>` | Each must exist in the body's open questions |
| `forced` | no | comma-separated phases | Written only when `--force` skipped a gate. An audit trail of a shortcut |
| `version` | no | e.g. `0.1.0-alpha`, or `none` | Planned in `2-design` (C23), confirmed in `5-publish`; tagged `v<version>` when the build completes. `none`: the build publishes nothing of its own |
| `stage` | no | `alpha`, `beta`, `full` | The version's stage; not set for `none` |
| `reopened` | no | comma-separated phases | Written when `phase --reopen` went back to a phase. An audit trail of rework |
| `rolled_back` | no | `<commit>..<commit>` | Written by `abandon`: the commit the code went back to and the build's last commit, from which anything rolled back can be recovered |
| `accepted` | no | a commit id | Written by the `3-development` sign-off: the exact commit the developer accepted. `check` confirms it exists |
| `updated` | yes | `YYYY-MM-DD` | Rewritten by any command that touches the file |

`status: signed-off` means *the current phase* is signed off and the build should advance. The
build is complete when every phase appears in `signed_off`.

`status: abandoned` is the exception: it describes the build, which has stopped for good at the
phase it was in. Set only by `pipeline abandon`, never by hand.

## Body

Prose, for humans, below the front matter:

1. **What this build is** — one paragraph.
2. **Why it is this build** — what it unblocks, or why now.
3. **What changed during the build** — decisions that moved the shape of the work, added as they
   happen, so a returning reader is not surprised by the documents. One dated line each, pointing
   at where the detail lives; the detail itself is written once, there.
4. **Open questions** — a table of `O<n>`, the question, and its status. Every `O<n>` mentioned
   anywhere in the build must appear here.
5. **Notes for whoever picks this up.**

There is deliberately **no phase log table**. It is duplicate state — front matter plus which
documents exist already encodes it, and the two will diverge. `pipeline status` renders it on
demand instead.

The general rule: *the state file records what cannot be derived. Everything derivable is
derived.*

## The size gate

`size: small` means the build is one document — this file and nothing else. No phase documents,
no MoSCoW table, and `check` does not ask for them. Work the phases inside this file.

This exists because the full ceremony is right for a subsystem and absurd for a null check, and a
workflow that cannot tell the difference gets abandoned by the people it is meant to help.

The developer decides at `new` time, and **you ask rather than assume**. Promotion from `small`
to `standard` mid-build is allowed; demotion is not.
