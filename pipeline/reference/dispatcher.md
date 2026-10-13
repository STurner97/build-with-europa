# The dispatcher

`~/.claude/skills/pipeline/scripts/pipeline` — Python 3, standard library only, no project
knowledge. It resolves its own directory, so it works wherever the skill is installed.

## Contracts

Every subcommand: prints what it changed, one line per change, so you learn the result without
re-reading files; is idempotent, so running it twice is running it once; exits `0` success, `1`
validation failure, `2` usage error; touches only front matter, never prose, except `evidence`
which appends; and **never invents content** — a script that writes requirements is a worse
agent, not a better script.

## Subcommands

### `new <slug> [--small] [--title "Human title"]`

Allocates the next build number, creates the folder and state file at `phase: 1-requirements`,
scaffolds `docs/project.md` if the project has no brief, and regenerates the index. Refuses a
slug already in use.

**Ask the architect about size before running this.**

### `status [build]`

Read-only. With no argument, a table across every build. With a build named, its full front
matter, which documents exist, which phases are signed off, and its open questions.

### `phase <name> [build] [--force]`

Creates the phase document from its template with a navigation header, sets `phase` and `gate`,
resets `status` to `in-progress`, regenerates the index.

Refuses while `status: blocked`. Refuses to enter a phase whose predecessors are unsigned.
Refuses to go back to an earlier phase unless `--reopen` is given; with it, that phase and every
later one are unsigned, the accepted commit is cleared if development is reopened, and the phase
is recorded in `reopened:`. This is how a defect found in review returns to development.
Refuses a retired phase name (`3-implementation`, `4-testing`, `5-review`) and says where its work
now lives, and refuses any name containing `release` as out of scope. Prints the phase's recommended model.
`--force` overrides and records the fact in `forced:` — a shortcut that leaves a trace.

On a `small` build it updates front matter and writes no document.

### `next "<text>" [build]`

Sets `next`, the one line that makes a build resumable. Use it rather than editing the state file,
because `phase` writes a placeholder and patching that by hand means guessing its current value.

### `signoff [build] [--phase <name>]`

Runs `check` and refuses on any failure. Records the phase in `signed_off`, sets
`status: signed-off`, sets `next` to the following phase, regenerates the index.

Signing off `3-development`, `4-review` or `5-publish` requires a clean working tree — each is
signed off against a commit. `3-development` records `HEAD` as `accepted:`. `5-publish` completes
the build and creates the tag `build/<NN>-<slug>`, and `v<version>` when a version is recorded — namespaced so build tags never collide with release versioning. On a
dirty tree it records nothing and says so.

### `check [build]`

Validates everything below. Run it before asking for sign-off, so the architect is never asked
to approve something that fails.

| Code | Checks |
|---|---|
| C1 | Front matter present, required keys present, values within vocabulary |
| C2 | `build` matches the folder name |
| C3 | `updated` is a real date, not in the future |
| C4 | `gate` and `next` are non-empty |
| C5 | `signed_off` is consistent with `phase` |
| C6 | Every signed-off phase and the current phase has its document |
| C7 | Requirement ids are unique, sit in the section matching their letter, and have text; at least one Must |
| C8 | **The Won't-have section exists and is non-empty** |
| C9 | The design mentions every Must id |
| C10 | **The design holds at least one evidence block** |
| C11 | Every `O<n>` referenced anywhere is declared in the state file; every `blocked_on` id exists |
| C12 | No `TODO` or `TBD` in a signed-off phase's document |
| C13 | A complete build has its git tag |
| C14 | The brief exists and its recorded commands resolve |
| C15 | Every markdown link in the build resolves |
| C16 | A test command is recorded once development starts |
| C17 | In development, every Must has a row in the acceptance table with a real verdict — not blank, `pending` or `not yet run` |
| C18 | A recorded `accepted` commit exists |
| C19 | Every signed-off phase document, and the current one, has an **Edit log** with a dated entry |
| C20 | In review, the **Final acceptance** table has real verdicts and **Next steps** is written |
| C21 | When the brief records a `publish` command, `5-publish` records a `version` and a `stage`; a stage is alpha, beta or full |

C8 and C10 are the two worth most: C8 is the only mechanical resistance to scope creep in the
whole workflow, and C10 is the only thing making evidence-not-assertion more than a hope.

HTML comments, fenced blocks and inline code spans are stripped before checking, so template
prompts, commented examples and illustrative links never read as content.

**C7–C10, C16, C17 and C19–C21 are completeness checks**: a phase in progress is supposed to fail them.
`signoff` always enforces every code, but the `Stop` hook ignores these while a phase is
`in-progress` or `blocked`, so an unfinished document never blocks a turn. They apply from the
moment a phase claims to be done.

### `evidence <command…>`

Runs the command through **bash** from the repository root and appends it with its output,
verbatim, under `## Evidence` in the current phase document. Records the exit status when
non-zero — a command that failed is evidence too, and an agent quietly retrying until something
passes is the behaviour this guards against.

Output longer than 60 lines is truncated with a count.

### `index`

Regenerates `docs/development/README.md` and every navigation header, from the state files. Only
fenced generated regions (`<!-- pipeline:nav -->`, `<!-- pipeline:index -->`) are rewritten; prose
is never touched. `new`, `phase` and `signoff` run it for you.

### `project [fact]`

Prints a fact from `docs/project.md` — `stack`, `test`, `build`, `lint`, `deploy`, `docs` — or all
of them. This is the only way a skill learns a project command.

### `hook --install | --uninstall | --status`

Registers the sign-off gate as a `Stop` hook in `~/.claude/settings.json`. Once per machine.

The gate exits silently in any repository with no builds, ignores completeness checks while a phase
is still in progress, and is released by `PIPELINE_GATE=off`. Any internal error exits 0 — it must
never trap a session.

Also preserved here: [origins-spec.md](origins-spec.md), the October 2026 draft recording why the
state file and dispatcher are shaped as they are.
