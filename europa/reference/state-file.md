# The state file

`docs/development/<YYYY-MM-DD>.<branch>.<slug>/0-build.md` for a build made of iterations, and
`docs/development/<id>.<slug>/0-build.md` for an old flat build, where the id is
`<INITIALS><YYMMDD>.<BRANCH>.<NN>` (see `europa id`; builds from before it are `<NN>-<slug>`). Each
iteration of a build has its own state file too, `<NN>-<slug>/0-iteration.md` (see *Builds made of
iterations* below). One per build, never one per project — a project has many builds in flight, often by several developers at once. Named `0-`
so it sorts above every phase document; the name is the instruction.

**A build is resumable when this file alone answers: what phase, what is next, what is
unresolved.** If it cannot, it is wrong.

## Front matter

Flat `key: value` pairs between `---` fences. Deliberately **not** YAML: no nesting, no block
syntax, no quoting rules to get wrong. Lists are comma-separated on one line.

```markdown
---
build: ST261007.master.01-save-management
phase: 2-design
status: awaiting-signoff
size: standard
owner: Alex Example
format: 2
signed_off: 1-requirements
signed_off_by: 1-requirements=Alex Example
gate: developer approves the design and feature plan, including any revised MoSCoW
next: the developer reviews the M4 split and the M8 tie-breaker
blocked_on: O1
updated: 2026-10-07
---
```

| Key | Required | Vocabulary | Notes |
|---|---|---|---|
| `build` | yes | `<id>.<slug>`, or older `<id>-<slug>` / `<NN>-<slug>` | Must equal the folder name. Allocated by `new`, never written by hand |
| `phase` | yes | `1-requirements`, `2-design`, `3-code`, `4-review`, `5-publish` | The phase in progress, not the last completed. A build from before 7 December 2026 says `3-development` here and in its other phase lists; it keeps that name, and the dispatcher reads it as `3-code` |
| `status` | yes | `in-progress`, `awaiting-signoff`, `blocked`, `signed-off`, `abandoned` | Describes the **current phase**, not the build |
| `size` | yes | `small`, `standard` | Drives the size gate |
| `owner` | no | a name | Written by `new` from `git config user.name`: the developer who drives the build and signs its gates. The hook and the build-guessing commands leave other owners' builds to them |
| `format` | no | an integer | The template format the build was written to; absent means 1. Checks added in a later format apply only from that format on. `europa format --upgrade` moves a build |
| `signed_off` | no | comma-separated phases | Recorded, not derived: sign-off is the developer's act |
| `signed_off_by` | no | comma-separated `<phase>=<name>` | Written by `signoff` from `git config user.name`: which developer approved each phase, so prose never needs a name |
| `gate` | yes | free text | The condition for leaving this phase. Never empty |
| `next` | yes | free text | One sentence, the immediate next action. The most valuable line in the file |
| `blocked_on` | no | comma-separated `O<n>` | Each must exist in the body's open questions |
| `forced` | no | comma-separated phases | Written only when `--force` skipped a gate. An audit trail of a shortcut |
| `published_by` | no | a build's folder name | Old flat builds only: written when the build that adopted it (D13) signs off publish. That build's publish is this one's, so this build's own `5-publish.md` is not required |
| `version`, `stage` | no | — | **Retired** with versions on 7 December 2026. Read and ignored in an old flat build; a build made of iterations must not have them (C1) |
| `reopened` | no | comma-separated phases | Written when `phase --reopen` went back to a phase. An audit trail of rework |
| `rolled_back` | no | `<commit>..<commit>` | Written by `abandon`: the commit the code went back to and the build's last commit, from which anything rolled back can be recovered |
| `step` | no | `write`, `verify`, `accept` | Only during `3-code`: the step the work is in. `phase 3-code` sets `write` and leaving the phase removes it; in between, edit it whenever the work moves to another step. A note for a resumed session: nothing checks it |
| `accepted` | no | a commit id | Written by the `3-code` sign-off: the exact commit the developer accepted. `check` confirms it exists |
| `updated` | yes | `YYYY-MM-DD` | Rewritten by any command that touches the file |

`status: signed-off` means *the current phase* is signed off and the build should advance. The
build is complete when every phase appears in `signed_off`.

`status: abandoned` is the exception: it describes the build, which has stopped for good at the
phase it was in. Set only by `europa abandon`, never by hand.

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
documents exist already encodes it, and the two will diverge. `europa status` renders it on
demand instead.

The general rule: *the state file records what cannot be derived. Everything derivable is
derived.*

## Lite builds

A build with `format: 4` is a lite build: one piece of work, with all five phases —
`1-scope`, `2-design`, `3-code`, `4-review`, `5-publish` — and their documents in its own folder,
and no iterations. Its `0-build.md` takes the keys above, except `size`; `phase` is one of those
five, and `signed_off` lists them in order. A lite build has no `iteration`, `takes` or
`adopted`, and is never adopted. `step` and `accepted` are kept here, as code is the build's own
phase. How a lite build differs in its documents: [lite.md](lite.md).

## Builds made of iterations

A build with `format: 3` is made of iterations. Its `0-build.md` records where the build stands;
each iteration's `0-iteration.md` records where that iteration stands. The keys above apply, with
these differences.

In `0-build.md`:

| Key | Required | Vocabulary | Notes |
|---|---|---|---|
| `phase` | yes | `1-scope`, `iterating`, `5-publish` | The build's level. `iterating` runs from the scope's sign-off until `phase 5-publish` |
| `iteration` | no | an iteration's folder name | The iteration in progress, or blank between iterations. Written by `iteration new`; C28 holds it to the one iteration in progress |
| `adopted` | no | comma-separated build folder names | Old flat builds this build takes as finished iterations (D13), written by `iteration adopt`. C30 checks each one |
| `size`, `step`, `accepted` | — | — | Not used at this level |

In `0-iteration.md`:

| Key | Required | Vocabulary | Notes |
|---|---|---|---|
| `iteration` | yes | `<NN>-<slug>` | Must equal the folder name |
| `phase` | yes | `2-design`, `3-code`, `4-review` | The iteration's phase in progress |
| `takes` | no | comma-separated requirement ids | The requirements in `../1-scope.md` this iteration delivers. Chosen in design and may change while it goes on; every id must be an M, S or C in the scope (C29) |
| `step`, `accepted` | no | as above | Kept here, because code is an iteration's phase |
| `status`, `signed_off`, `signed_off_by`, `gate`, `next`, `blocked_on`, `reopened`, `rolled_back`, `updated` | | as above | Describe the iteration, not the build |

Nothing checks that the iterations add up until publish: C27 requires every M, S and C in the
scope to be taken by an iteration whose review is signed off, and `phase 5-publish` refuses until
it holds.

## The size gate

Old flat builds only: a build made of iterations has no `size`. `size: small` means the build is
one document — this file and nothing else. No phase documents,
no MoSCoW table, and `check` does not ask for them. Work the phases inside this file.

This exists because the full ceremony is right for a subsystem and absurd for a null check, and a
workflow that cannot tell the difference gets abandoned by the people it is meant to help.

The developer decides at `new` time, and **you ask rather than assume**. Promotion from `small`
to `standard` mid-build is allowed; demotion is not.
