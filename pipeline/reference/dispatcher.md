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

Allocates the build's id, creates the folder `<id>.<slug>` and its state file at
`phase: 1-requirements` with `owner:` from `git config user.name`, scaffolds `docs/project.md`
if the project has no brief, and regenerates the index.

**Ask the developer about size before running this.**

### `id [--parse <build>]`

Read-only. Prints the id `new` would allocate and how each part was derived; `--parse` prints
the parts of an existing build's name. A build id is `<INITIALS><YYMMDD>.<BRANCH>.<NN>`, for
example `ST261019.master.01`, and the folder adds the slug: `ST261019.master.01.save-management`.

- **Initials** — `git config pipeline.initials` if set, else the first letter of each word of
  `user.name`. Set the override when two people share initials.
- **Date** — the day `new` runs.
- **Branch** — the branch checked out, lowercased, with anything outside `a-z 0-9 -` turned into
  `-` (`feature/X_y` becomes `feature-x-y`). A detached HEAD is refused. The branch names where
  the build began; it does not change when the build is merged.
- **NN** — the next number for that initials, date and branch.

A sequential number cannot be made safe under git — two branches pushed at the same time take the
same one — but who, when and where can only collide with yourself, and `new` scans your own
folders. Builds named `NN-slug` before this are still read and never renamed. **Never write an id
by hand**; run `new`, or `id` to preview one.

### `status [build]`

Read-only. With no argument, a table across every build, oldest first (by the id's date, then
initials; legacy numbered builds first). With a build named, its full front matter, which
documents exist, which phases are signed off, and its open questions.

Commands that take an optional build fall back to the one the working directory sits in, then
the only unfinished build, then the only unfinished build **owned by the current git user** — so
a teammate's build merged in from their branch does not make every command ask which you mean.
When that still leaves several, builds with `status: awaiting-version` drop out: a build waiting
for its version is not being worked on.

Below the table, one line per version with a waiting member: how many members wait, and what
holds the rest (`version 2026-11-02: 1 of 2 waiting; held by … in 3-development (in-progress)`).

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

### `signoff [build] [--phase <name>]` · `signoff --version <v> [--keep-name]`

Runs `check` and refuses on any failure. Records the phase in `signed_off`, sets
`status: signed-off`, sets `next` to the following phase, regenerates the index.

Records who signed in `signed_off_by`, from `git config user.name`; a phase reopened and signed
again keeps only its latest signer. The build's owner signs every gate of it: a sign-off by
someone else is recorded, with a note saying so.

Signing off `3-development`, `4-review` or `5-publish` requires a clean working tree — each is
signed off against a commit. `3-development` records `HEAD` as `accepted:`. `5-publish` completes
the build and creates the tag `build/<id>.<slug>`, and `v<version>` when a version other than
`none` is recorded — namespaced so build tags never collide with release versioning. When the
brief records a `main` branch and this is not it, it says so: tags belong on the commit that went
live. It then prints the `git push <remote> <tags>` command, naming the remote the branch tracks,
since `git push` sends no tags, and notes that a tag is not a GitHub Release. It never pushes. On
a dirty tree it records nothing and says so.

A build's own `5-publish` sign-off is refused when the build is `awaiting-version`, or while
another unfinished build names the same version: it names `--version` instead, so no member tags
a version alone. In a project that **deploys**, it also runs the go-live precheck (below) for the
build going live alone, reading acknowledged builds from its `5-publish.md`, or from its state
file for a small build.

`--version <v>` signs off `5-publish` for every member of a version at once. It gathers every
problem first: the go-live precheck, C30 on the version document, and the full `check` of every
member, so each member's C25 still holds. It refuses on any of them or on a dirty tree, and
records nothing. Otherwise it signs off each member and tags every `build/<id>.<slug>` and
`v<version>` at `HEAD`, with the same `main` warning and push command.

### `version <v> [--rename <new>]`

The builds that go live together. Lists the version's members (every unfinished build whose
`version:` is `<v>`) and how ready each is; creates `docs/development/versions/<v>.md` from the
version template if it is not there; refreshes its generated members list between
`<!-- pipeline:members -->` fences; then runs the **go-live precheck** and exits 1 on any problem.

The precheck reads the commit that would go live: the tip of the brief's `main` branch, else
`HEAD`. It prints the commit, and reads the local branch, so fetch first. A build counts as
merged when its state file is in that commit with `4-review` signed off, which reads the same
after a merge, a squash or a rebase.

| Code | Precheck |
|---|---|
| C28 | A member is not waiting; is not merged with review signed off in the go-live commit; or, for a distributable, members disagree on stage |
| C29 | An unfinished build that is not going live is in the go-live commit, and *Also in this commit* has no row for it, a row with no reason, or a row whose Agreed cell is not a date |
| C30 | At `signoff --version` only: the version document has an empty *What was delivered* or no dated edit-log entry |
| C31 | At sign-off, in a project that deploys: the version is a working name, not a go-live date (`YYYY-MM-DD`, or `YYYY-MM-DD.2`). Rename it first; `--keep-name` tags it as it is, for a project whose scheme is not dates |

`--rename <new>` renames a version that has not gone live: every member's `version:`, the
document (moved to `versions/<new>.md`, its `# Version` title renamed) and every
`../versions/<old>.md` link in the members' documents. It refuses a name another build already
uses (to move one build, change its `version:` instead), a name tagged as `v<new>`, and a name
whose document already exists.

`none` is never a version here, nor to `signoff --version`: it means a build goes live alone, and
gathering every such build would sweep in builds that have nothing to do with each other.

### `check [build]`

Validates everything below. Run it before asking for sign-off, so the developer is never asked
to approve something that fails.

In a project that **deploys**, `check` also runs the go-live precheck (C28, C29, under `version`)
for a build in `5-publish` going live alone, before its publish is signed off. The sign-off
comes after the go-live, so `check` is where a build that would go live unannounced is named
first. The `Stop` hook does not run it.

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
| C14 | The brief exists; `delivery` and `merge`, when recorded, are known words |
| C15 | Every markdown link in the build resolves |
| C16 | A test command is recorded once development starts |
| C17 | In development, every Must has a row in the acceptance table with a real verdict — not blank, `pending` or `not yet run` |
| C18 | A recorded `accepted` commit exists — unless the brief records `merge: squash` or `rebase`, which replace a branch's commits by design |
| C19 | Every signed-off phase document, and the current one, has an **Edit log** with a dated entry |
| C20 | In review, the **Final acceptance** table has real verdicts and **Next steps** is written |
| C21 | Until publish is signed off: when the project delivers, a `version` (or `none`) is recorded, with a `stage` for a distributable, and the version is not already tagged; a stage is alpha, beta or full |
| C22 | Format 2: every M, S and C row says how it is **accepted** and is **agreed** — a date or `fix`, not blank or `proposed` |
| C23 | Format 2, from design: a `version` (or `none`) is planned, with a `stage` unless the project deploys |
| C24 | Format 2, from review: **Requirements met** has a row for every M, S and C, with a real verdict now |
| C25 | Format 2, in publish: every requirement review owes to publish has a **Delivery test** row (an install test, or a live check; `Install test` still counts) with a real result |
| C26 | Every command the brief records — `test`, `build`, `lint`, `deploy`, `publish` — resolves on this machine. A step done by hand is written `manual: …` and never looked for |
| C27 | `awaiting-version` only in `5-publish`, with a version other than `none`, and with `4-review` signed off |

C8 and C10 are the two worth most: C8 is the only mechanical resistance to scope creep in the
whole workflow, and C10 is the only thing making evidence-not-assertion more than a hope.

HTML comments, fenced blocks and inline code spans are stripped before checking, so template
prompts, commented examples and illustrative links never read as content.

**C7–C10, C16, C17 and C19–C25 are completeness checks**: a phase in progress is supposed to
fail them.
`signoff` always enforces every code, but the `Stop` hook ignores these while a phase is
`in-progress`, `blocked` or `awaiting-version`, so an unfinished document, or a live check still
to come, never blocks a turn. They apply from the
moment a phase claims to be done.

**C26 is true of a machine, not of the work**: `check` and `signoff` report it, the hook never
blocks on it, so a teammate without a tool is not trapped.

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

The generated regions are a pure function of the state files, so two branches that both changed
builds conflict there on merge. Resolve such a conflict by taking either side, running `index`,
and committing the result.

### `abandon [build] [--dry-run] [--keep <path>]... [--include-shared]`

Stops a build for good. Finds the commit before the build began (the parent of the commit that
added its state file; git's empty tree if that was the repository's first) and lists every file
changed since: documentation, meaning anything under `docs/` or ending `.md`, is kept, and so is
any `--keep` path or folder; so is any **shared** file — one also changed since the build began
by a commit merged in from another branch, or by someone other than the build's owner — since
rolling it back would undo a teammate's work (`--include-shared` rolls those back too);
everything else is rolled back. Added files are removed and changed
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
headings (`Slice plan` to `Feature plan`; `Distributable`, `Install test` and `Withdrawing it`
to `What was delivered`, `Delivery test` and `Rolling back`) renamed, missing required sections
added with `_Not recorded: added by pipeline format._`. Unknown sections stay after the one
they followed; optional ones are never added, except *Also in this commit* in the `5-publish.md`
of a build in a project that deploys whose publish is not signed off, which the go-live precheck
reads; text is never changed. `--upgrade` also sets
`format:` to the current format. `--dry-run` prints and writes nothing. See
[migration.md](migration.md).

### `project [fact]`

Prints a fact from `docs/project.md` — `stack`, `test`, `build`, `lint`, `delivery`, `deploy`,
`publish`, `main`, `merge`, `commits`, `docs` — or all of them. This is the only way a skill
learns a project command or a team convention. Any other two-column fact row is readable too.

| Fact | Means | When it is a dash |
|---|---|---|
| `delivery` | `distribute` (a package people install), `deploy` (a service someone puts live) or `none` | `distribute` if `publish` is recorded, else `none` |
| `deploy` | Puts a build on a test or staging environment for review | No test environment |
| `publish` | Packages the distributable, or puts the build live | Nothing to publish yet |
| `main` | The branch that goes live | No branch rules |
| `merge` | `merge`, `squash` or `rebase`: how a branch reaches `main` | `merge` |
| `commits` | The team's commit message convention | Caveman (terse, no filler) |

A command a person performs by hand is recorded as `manual: <who does what>` — for example
`manual: the developer publishes to the live server`. No machine can run it, so C26 does not look
for it, and the skills treat it as the developer's step: the agent prepares it and verifies it.

### `suggest [--build <name>] [--all]`

Prints the commits the developer should make, and makes none. It reads git only, through
`gitread.py`, which refuses every subcommand but `status`, `log`, `diff` and `rev-parse`; a test
tries `commit`, `add`, `push`, `tag`, `reset` and others against it.

Output: the number of pending files; the **message style** and where it came from; up to three
recent subjects as examples; then one suggested commit per concern, each with its files, a
`git add -- <files>` line and a `git commit -m '<message>'` line. The words for what changed are
left as `<what changed>` for the agent to write.

- **Message style.** The brief's `commits` fact wins (the first backticked pattern in it, with
  `<App>` or `<Area>` filled from the group). Otherwise it is learned from the last 30 non-merge
  subjects: the commonest leading part, as `<prefix> - <App> - <what changed>`, used only when at
  least half of them follow it, and printed with how many do. With no convention it falls back to
  a plain `<what changed>` subject.
- **Groups.** Files under `docs/development/` that belong to this build (or sit at its top
  level, like the index) are one group labelled `Docs`; every other file groups by its top-level
  folder, so a change to one application is never suggested together with another's. Which build
  is "this build" is `--build`, else the current one.
- **Listed, never suggested.** Run-time output (`bin`, `obj`, `node_modules`, `__pycache__`,
  `*.log`, `*.db` and the like) and other builds' documents appear under "check before
  committing".
- `--all` prints one commit for everything pending. A clean tree prints "nothing to commit" and
  exits 0.

`signoff` runs the same output beneath its "working tree is not clean" refusal.

### `hook --install | --uninstall | --status`

Registers the sign-off gate as a `Stop` hook in `~/.claude/settings.json`. Once per machine.

The gate exits silently in any repository with no builds, enforces only the builds the current
git user owns (and legacy builds with no owner), ignores completeness checks while a phase is
still in progress, never blocks on C26, and is released by `PIPELINE_GATE=off`. Any internal
error exits 0 — it must never trap a session.

Also preserved here: [origins-spec.md](origins-spec.md), the October 2026 draft recording why the
state file and dispatcher are shaped as they are.
