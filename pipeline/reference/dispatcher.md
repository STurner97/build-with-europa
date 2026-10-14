# The dispatcher

`~/.claude/skills/pipeline/scripts/pipeline` — Python 3, standard library only, no project
knowledge. It resolves its own directory, so it works wherever the skill is installed.

## Contracts

Every subcommand: prints what it changed, one line per change, so you learn the result without
re-reading files; is idempotent, so running it twice is running it once; exits `0` success, `1`
validation failure, `2` usage error; touches only front matter, never prose, except `evidence`
which appends and `format`, which moves whole sections and adds marked empty ones; and **never
invents content** — a script that writes requirements is a worse
agent, not a better script.

## Subcommands

### `new <slug> [--small] [--title "Human title"]`

Allocates the next build number, creates the folder and state file at `phase: 1-requirements`,
scaffolds `docs/project.md` if the project has no brief, and regenerates the index. Refuses a
slug already in use.

**Ask the developer about size before running this.**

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

Records who signed in `signed_off_by`, from `git config user.name`.

Signing off `3-development`, `4-review` or `5-publish` requires a clean working tree — each is
signed off against a commit. `3-development` records `HEAD` as `accepted:`. `5-publish` completes
the build and creates the tag `build/<NN>-<slug>`, and `v<version>` when a version other than
`none` is recorded — namespaced so build tags never collide with release versioning. It then
prints the `git push origin <tags>` command, since `git push` sends no tags, and notes that a tag
is not a GitHub Release. It never pushes. On a dirty tree it records nothing and says so.

### `check [build]`

Validates everything below. Run it before asking for sign-off, so the developer is never asked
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
| C21 | Until publish is signed off: when the brief records a `publish` command, a `version` (or `none`) and a `stage` are recorded, and the version is not already tagged; a stage is alpha, beta or full |
| C22 | Format 2: every M, S and C row says how it is **accepted** and is **agreed** — a date or `fix`, not blank or `proposed` |
| C23 | Format 2, from design: a `version` (or `none`) is planned, with a `stage` |
| C24 | Format 2, from review: **Requirements met** has a row for every M, S and C, with a real verdict now |
| C25 | Format 2, in publish: every requirement review owes to publish has an install test row with a real result |

C8 and C10 are the two worth most: C8 is the only mechanical resistance to scope creep in the
whole workflow, and C10 is the only thing making evidence-not-assertion more than a hope.

HTML comments, fenced blocks and inline code spans are stripped before checking, so template
prompts, commented examples and illustrative links never read as content.

**C7–C10, C16, C17 and C19–C25 are completeness checks**: a phase in progress is supposed to
fail them.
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

Regenerates `docs/development/README.md`, `docs/development/VERSIONS.md` and every navigation
header, from the state files. Only fenced generated regions (`<!-- pipeline:nav -->`,
`<!-- pipeline:index -->`, `<!-- pipeline:versions -->`) are rewritten; prose is never touched.
`VERSIONS.md` is created once a build records a version or the brief records `publish`, with the
default scheme from [versioning.md](versioning.md) below its fence for the project to own. Fences
written as `gravity:` before the skill was renamed are renamed in place. `new`, `phase` and
`signoff` run it for you.

### `abandon [build] [--dry-run] [--keep <path>]...`

Stops a build for good. Finds the commit before the build began (the parent of the commit that
added its state file; git's empty tree if that was the repository's first) and lists every file
changed since: documentation, meaning anything under `docs/` or ending `.md`, is kept, and so is
any `--keep` path or folder; everything else is rolled back. Added files are removed and changed
or deleted ones restored from that commit, staged and **not committed**, so the agent's record
of why goes into the same commit. Sets `status: abandoned` and `next`, and records
`rolled_back: <before>..<last>`.

`--dry-run` lists and changes nothing. Refuses a dirty tree and a complete build; abandoning an
abandoned build says so and does nothing. Afterwards `phase` and `signoff` refuse the build,
`check` holds it to bookkeeping only (C1–C6, C11–C15, C18), and it leaves `VERSIONS.md` and
`candidates`.

### `candidates [build] [--all]`

Read-only. Quotes what the last finished build left for the next: Won't-have rows not yet settled
(dropped, moved or outside the workflow are skipped), review issues sized outside the build, and
review's next steps. `--all` covers every finished build. The start of the requirements
conversation; it decides nothing.

### `format [build] [--upgrade] [--dry-run]`

Brings documents to the current templates' layout: known sections in template order, renamed
headings (`Slice plan` to `Feature plan`) renamed, missing required sections added with
`_Not recorded: added by pipeline format._`. Unknown sections stay after the one they followed;
optional ones are never added; text is never changed. `--upgrade` also sets `format:` to the
current format. `--dry-run` prints and writes nothing. See [migration.md](migration.md).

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
