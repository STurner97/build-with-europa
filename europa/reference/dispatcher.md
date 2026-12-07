# The dispatcher

`~/.claude/skills/europa/scripts/europa` — Python 3, standard library only, no project
knowledge. It resolves its own directory, so it works wherever the skill is installed.

## Contracts

Every subcommand: prints what it changed, one line per change, so you learn the result without
re-reading files; is idempotent, so running it twice is running it once; exits `0` success, `1`
validation failure, `2` usage error; touches only front matter, never prose, except `evidence`
which appends and `format`, which moves whole sections and adds marked empty ones; and **never
invents content** — a script that writes requirements is a worse
agent, not a better script.

## Subcommands

### `new <slug> [--lite] [--title "Human title"]`

Creates the folder `<YYYY-MM-DD>.<branch>.<slug>` and its state file at `phase: 1-scope`, with
`owner:` from `git config user.name`; scaffolds `docs/project.md` if the project has no brief,
and regenerates the index. Refuses a name that already exists.

Without `--lite` the build is made of iterations (`format: 3`). With `--lite` it is a **lite
build** (`format: 4`): one piece of work, every phase in one folder, no iterations
(plans/lite-builds.md). **The developer chooses; ask before running this.** `--small` is
retired and says to use `--lite`. Old flat builds are no longer created.

### `id [--parse <build>]`

Read-only. Prints the id `new` would allocate and how each part was derived; `--parse` prints
the parts of an existing build's name. A build id is `<INITIALS><YYMMDD>.<BRANCH>.<NN>`, for
example `ST261019.master.01`, and the folder adds the slug: `ST261019.master.01.save-management`.

- **Initials** — `git config europa.initials` if set, else the first letter of each word of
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

A build made of iterations shows its iteration in progress, with the phase and step
(`01-first 3-code/verify`); named, it lists the scope, each iteration's documents, any adopted
builds and publish. An old build adopted by an unfinished build shows as `adopted`, going live
with that build, and is not counted as in progress when a command picks the build.

Commands that take an optional build fall back to the one the working directory sits in, then
the only unfinished build, then the only unfinished build **owned by the current git user** — so
a teammate's build merged in from their branch does not make every command ask which you mean.

### `phase <name> [build] [--force]`

Creates the phase document from its template with a navigation header, sets `phase` and `gate`,
resets `status` to `in-progress`, regenerates the index. Entering `3-code`, or reopening it, sets
`step: write`; staying in it keeps the step; leaving it removes the line. `status` shows the step
as `3-code/verify`. `3-development` is accepted as the old name for `3-code`.

Refuses while `status: blocked`. Refuses to enter a phase whose predecessors are unsigned.
Refuses to go back to an earlier phase unless `--reopen` is given; with it, that phase and every
later one are unsigned, the accepted commit is cleared if code is reopened, and the phase
is recorded in `reopened:`. This is how a defect found in review returns to code.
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

Records who signed in `signed_off_by`, from `git config user.name`; a phase reopened and signed
again keeps only its latest signer. The build's owner signs every gate of it: a sign-off by
someone else is recorded, with a note saying so.

In a lite build, it then names each row of the phase's document recorded as
`Not checked: risk accepted (score n)`: a risk the developer accepted by signing off.

Signing off `3-code`, `4-review` or `5-publish` requires a clean working tree — each is
signed off against a commit. `3-code` records `HEAD` as `accepted:`. `5-publish` completes
the build and creates the tag `build/<name>` — namespaced so build tags never collide with any
release tags the project keeps. There are no version tags: versions were removed. When the
brief records a `main` branch and this is not it, it says so: tags belong on the commit that went
live. It then prints the `git push <remote> <tags>` command, naming the remote the branch tracks,
since `git push` sends no tags, and notes that a tag is not a GitHub Release. It never pushes. On
a dirty tree it records nothing and says so.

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
| C14 | The brief exists; `delivery` and `merge`, when recorded, are known words |
| C15 | Every markdown link in the build resolves |
| C16 | A test command is recorded once code starts |
| C17 | In code, every Must has a row in the acceptance table with a real verdict — not blank, `pending` or `not yet run` |
| C18 | A recorded `accepted` commit exists — unless the brief records `merge: squash` or `rebase`, which replace a branch's commits by design |
| C19 | Every signed-off phase document, and the current one, has an **Edit log** with a dated entry |
| C20 | In review, the **Final acceptance** table has real verdicts and **Next steps** is written |
| C21 | Retired with versions (7 December 2026) |
| C22 | Format 2: every M, S and C row says how it is **accepted** and is **agreed** — a date or `fix`, not blank or `proposed` |
| C23 | Retired with versions (7 December 2026) |
| C24 | Format 2 and later, from review: **Requirements met** has a row for every M, S and C, with a real verdict now |
| C25 | Format 2 and later, in publish: every requirement review owes to publish has a **Delivery test** row (an install test, or a live check; `Install test` still counts) with a real result |
| C26 | Every command the brief records — `test`, `build`, `lint`, `deploy`, `publish` — resolves on this machine. A step done by hand is written `manual: …` and never looked for |
| C27 | Builds made of iterations, in publish: every M, S and C in `1-scope.md` is in the `takes` of an iteration whose review is signed off, with a real verdict now that is not a fail. `phase 5-publish` refuses until it holds |
| C28 | Builds made of iterations: at most one iteration is in progress, and the build's `iteration:` names it |
| C29 | Builds made of iterations: every id in an iteration's `takes` is an M, S or C in `1-scope.md` |
| C30 | Adoption (D13): every `adopted:` build is an old flat build in this repository, not abandoned, with its review signed off, adopted by one build only; an old build's `published_by:` names the build that adopted it |
| C31 | Lite builds: every rated-check table — design's *Checks*, code's *Acceptance*, review's *Final acceptance* rows, publish's *Delivery test* — rates each row's likelihood and impact 1 to 3, and its *Who* is the one the rating gives (Developer when impact is 3 or the score is 4 or more). The design plans a row for every Must. From code on, every row has a result: a Developer row a real one; an Agent row one citing the document's quoted evidence, or `Not checked: risk accepted (score n)` with its own score |

In a build made of iterations the checks split by level: the scope's checks (C7, C8, C22) run on
`1-scope.md`, and each iteration is held to its own sign-offs, design (C9, C10, over its
`takes`), acceptance (C17), review (C20, C24) and edit logs, with its name before each problem.
C8 there also refuses a Won't-have that goes to another build (D15).

In a lite build every check runs on the build's own documents, for each phase it has reached:
C7 and C8 on `1-scope.md` (C8 also refuses a Won't-have waiting for a later iteration, since a
lite build has none; there is no C22), C9, C10 and C31 on the design, C17 and C31 on code, C20,
C24 and C31 on review, and C25 and C31 on publish. Review's C20 takes `None: review changed
nothing.` in place of final acceptance rows, unless an issue's outcome reads *Fixed*.

**A result is stricter outside old flat builds.** In a lite build and a build made of
iterations, a verdict or result that is still awaited — "Awaiting…", "not run", "waits…" — is
refused as well as blank, `pending` and `not yet run` (C17, C20, C24, C25, C27, C31). Old flat
builds keep the older test (D12). In *Owed to publish*, any text but a dash is owed.

C8 and C10 are the two worth most: C8 is the only mechanical resistance to scope creep in the
whole workflow, and C10 is the only thing making evidence-not-assertion more than a hope.

HTML comments, fenced blocks and inline code spans are stripped before checking, so template
prompts, commented examples and illustrative links never read as content.

**C7–C10, C16, C17, C19–C25, C27 and C31 are completeness checks**: a phase in progress is supposed to
fail them.
`signoff` always enforces every code, but the `Stop` hook ignores these while a phase is
`in-progress` or `blocked`, so an unfinished document never blocks a turn. They apply from the
moment a phase claims to be done.

**C26 is true of a machine, not of the work**: `check` and `signoff` report it, the hook never
blocks on it, so a teammate without a tool is not trapped.

### `evidence [--build <build>] <command…>`

Runs the command through **bash** from the repository root and appends it with its output,
verbatim, under `## Evidence` in the current phase document. With several builds in progress,
name the build with `--build`, which must come first: everything after it is the command. Records the exit status when
non-zero — a command that failed is evidence too, and an agent quietly retrying until something
passes is the behaviour this guards against.

Output longer than 60 lines is truncated with a count.

### `index`

Regenerates `docs/development/README.md` and every navigation header, from the state files. Only
fenced generated regions (`<!-- europa:nav -->`, `<!-- europa:index -->`) are rewritten; prose is
never touched. A `VERSIONS.md` from before versions were removed is left as it is: old build
documents link to it. Fences
written as `gravity:` before the skill was renamed are renamed in place. `new`, `phase` and
`signoff` run it for you.

For a build made of iterations, the index gives a row to each iteration under its build, and
*By phase* lists the scope, each iteration's design, code and review, and the build's publish.
Every document's navigation header says where it is -- build, iteration, phase of five -- and
links to the scope, the neighbouring phases, the iteration and build state files, publish, and
the adopted builds. An abandoned iteration keeps the navigation it had when it stopped.

The generated regions are a pure function of the state files, so two branches that both changed
builds conflict there on merge. Resolve such a conflict by taking either side, running `index`,
and committing the result.

### `promote [build] [--slug <slug>]`

Turns a lite build into a build made of iterations (`format: 3`), when scope or design shows the
work has parts the developer would want to run and judge separately. **The developer decides;
recommend it, then ask.** Only during scope and design: it refuses once code has started — the
build's phase is past design, or its `3-code.md` exists, which a reopen does not remove — and
refuses a build that is not lite. Nothing turns a build back into a lite one.

- `1-scope.md` stays. Its requirement tables gain an *Agreed* column: `with the scope` when the
  scope was signed off (it was agreed as a whole), else `proposed`, so the developer agrees each
  row as in any build made of iterations (C22). It gains an empty *Iteration plan*, and the lite
  template's prompts, where still present word for word, become the full template's.
- In design, `2-design.md` moves into the first iteration, `01-<slug>/` (the build's own slug
  unless `--slug` names one), with a new `0-iteration.md` in phase `2-design` and an empty
  `takes:`. A design already signed off is unsigned: the iteration's design is approved again,
  for what it takes. The build moves to `iterating`.
- Each document changed gets a dated edit-log line, and the build's state file a line under
  *what changed during the build*. Files are moved, never committed: run `suggest` after.

### `iteration new <slug> [build] [--title "Human title"]`

Starts the next iteration of a build made of iterations: `<NN>-<slug>/` with `0-iteration.md` and
`2-design.md`, named in the build's `iteration:`. Refuses before `1-scope` is signed off, in
publish, and while another iteration is in progress.

### `iteration adopt <old build>... [build]`

Takes old flat builds whose review is signed off into a build made of iterations (D13), recorded
in its `adopted:`. Name each by its folder or its id. Each counts as an iteration that passed
review; its folder stays where it is. The scope cites what each met as `<id>/<requirement>`
(`ST261021.teacher-dashboard.01/M3`) for coverage (C27), and the delivery test cites what each
review owes the same way (C25). Refuses before `1-scope` is signed off, in publish, and a build
another build already adopts. Signing off the adopting build's publish signs off each adopted
build's `5-publish` too, records `published_by:`, and tags it: the one change ever made to an old
build's files.

### `abandon [build] [--iteration <name>] [--dry-run] [--keep <path>]... [--include-shared]`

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
`check` holds it to bookkeeping only (C1–C6, C11–C15, C18), and it leaves `candidates`.

In a build made of iterations, `--iteration <name>` (or its number, `01`) abandons one unfinished
iteration instead: the rollback starts from the commit before its `0-iteration.md` was added, the
iteration is marked abandoned, and the build is free for the next one. What it took is met by
nothing now (C27) until another iteration takes it or the scope moves it to Won't-have. Abandoning
the whole build also marks its iteration in progress abandoned.

### `candidates [build] [--all]`

Read-only. Quotes what the last finished build left for the next: Won't-have rows not yet settled
(dropped, moved or outside the workflow are skipped), review issues sized outside the build, and
review's next steps. `--all` covers every finished build. The start of the requirements
conversation; it decides nothing.

### `format [build] [--upgrade] [--dry-run]`

Brings documents to the current templates' layout: known sections in template order, renamed
headings (`Slice plan` to `Feature plan`; `Distributable`, `Install test` and `Withdrawing it`
to `What was delivered`, `Delivery test` and `Rolling back`) renamed, missing required sections
added with `_Not recorded: added by europa format._`. Unknown sections stay after the one
they followed; optional ones are never added; text is never changed. `--upgrade` also sets
`format:` to the current format. `--dry-run` prints and writes nothing. See
[migration.md](migration.md).

### `project [fact]`

Prints a fact from `docs/project.md` — `stack`, `test`, `build`, `lint`, `delivery`, `deploy`,
`publish`, `main`, `merge`, `commits`, `docs` — or all of them. This is the only way europa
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
for it, and europa treats it as the developer's step: the agent prepares it and verifies it.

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
still in progress, and never blocks on C26. It is intended behaviour, not something to switch off. Any internal
error exits 0 — it must never trap a session.

Also preserved here: [origins-spec.md](origins-spec.md), the October 2026 draft recording why the
state file and dispatcher are shaped as they are.
