# The state files

`0-build.md` in each build's folder, and `0-iteration.md` in each iteration's folder of a build
made of iterations. Named `0-` so they sort first; read them before any other file. **A build is
resumable when its state files alone answer: what phase, what is next, what is unresolved.**

## Front matter

Flat `key: value` pairs between `---` fences: deliberately not YAML, so no nesting or quoting
rules. Lists are comma-separated on one line.

```markdown
---
build: 2026-12-07.teacher-dashboard.deep-insights
format: 3
phase: iterating
status: in-progress
owner: Alex Example
iteration: 02-filters
signed_off: 1-scope
signed_off_by: 1-scope=Alex Example
gate: every iteration has passed review and every Must is met by one
next: the developer reviews the M4 split and the M8 tie-breaker
blocked_on: O1
updated: 2026-12-07
---
```

| Key | Required | Notes |
|---|---|---|
| `build` | yes | Equals the folder name. Written by `new`, never by hand |
| `format` | no | 3 a build of iterations, 4 a lite build, 1 or 2 (or absent) an old flat build. Checks added in a later format apply only from that format |
| `phase` | yes | The phase in progress, not the last completed |
| `status` | yes | `in-progress`, `awaiting-signoff`, `blocked`, `signed-off` (this phase; advance), `abandoned` (the whole build or iteration, set only by `abandon`) |
| `owner` | no | From `git config user.name` at `new`. Signs every gate; the hook and the build-guessing commands leave other owners' builds alone |
| `signed_off`, `signed_off_by` | no | Phases signed off, and `<phase>=<name>` for who. Written by `signoff` only |
| `gate` | yes | The condition for leaving this phase. Never empty |
| `next` | yes | One sentence, the immediate next action, naming who does what. The most valuable line |
| `blocked_on` | no | `O<n>` ids, each in the body's open questions |
| `step` | no | `write`, `verify` or `accept`, during `3-code` only. A note for a resumed session; nothing checks it |
| `accepted` | no | The commit the `3-code` sign-off accepted |
| `forced`, `reopened` | no | Audit trails of `--force` and `--reopen` |
| `standards` | no | `on` or `off`, a build of iterations only. Written `on` by `new`; `off` only when the developer opts out at the scope gate. On, every iteration audits and builds to the design patterns and code standards ([../actions/audit.md](../actions/audit.md#in-a-build)) |
| `rolled_back` | no | `<before>..<last>`, written by `abandon` |
| `updated` | yes | Rewritten by any command that touches the file |

### A build of iterations (`format: 3`)

`0-build.md`: `phase` is `1-scope`, `iterating` (from the scope's sign-off) or `5-publish`.
`iteration` names the iteration in progress, or is blank (C28). `adopted` lists old flat builds
taken in as finished iterations (C30). No `step`, `accepted` or `size`.

`0-iteration.md`: `iteration` equals its folder name; `phase` is `2-design`, `3-code` or
`4-review`; `takes` lists the scope's M, S and C ids it delivers (C29). `step`, `accepted`, and
the shared keys describe the iteration.

### A lite build (`format: 4`)

One `0-build.md`, phases `1-scope` to `5-publish`, with `step` and `accepted`. No `iteration`,
`takes`, `adopted` or `size`. See [lite.md](lite.md).

### An old flat build (`format:` 1 or 2)

Phases `1-requirements` to `5-publish`, all at the build's level; one from before 7 December 2026
may say `3-development`, which it keeps and the dispatcher reads as `3-code`. Names are
`<INITIALS><YYMMDD>.<BRANCH>.<NN>.<slug>` (`europa id` explains one) or, older, `<NN>-<slug>`.
Extra keys:

- `size`: `small` or `standard`. A small build is this file alone: no phase documents, and `check`
  asks for none. Small may become standard, never the reverse.
- `published_by`: the build that adopted it and published it.
- `version`, `stage`: retired with versions; read and ignored. A newer build must not have them.

## Body

Prose for people, after the front matter:

1. **What this build (or iteration) is**, in a paragraph.
2. **Why it is this build**: what it unblocks, why now.
3. **What changed during the build**: one dated line per decision that moved the shape of the
   work, pointing at where the detail is written.
4. **Open questions**: a table of `O<n>`, question, status. Every `O<n>` used anywhere in the
   build is declared here.
5. **Notes for whoever picks this up.**

There is no phase log: the front matter and which documents exist already say it, and
`europa status` shows it. The state file records what cannot be derived.
