# The dispatcher

`~/.claude/skills/europa/scripts/europa`: Python 3, standard library only, no project knowledge.

Every command prints what it changed, one line each; is idempotent; exits `0` on success, `1` on
a validation failure, `2` on a usage error; touches only front matter (except `evidence`, which
appends, and `format`, which moves sections); and **never invents content**. Outside the
documents it writes only the untracked id list of C34, under the git folder, and the
remote-tracking refs that `update` fetches into Europa's own checkout.

A command that takes an optional build uses the folder you are in, else the only unfinished
build, else the only unfinished build owned by the current git user. With several, it says so:
name the build.

## Commands

### `update [--check]`

Run immediately before `new`, and at no other time. **It never pulls.** It works on Europa's
own checkout, found from the script's path, never the project or the cwd. It fetches the
upstream of the checked-out branch, with a 15-second limit and no credential prompt, then
prints one of:

- `europa is up to date (<sha>)`.
- Behind, with nothing ahead and a clean working tree: the count, the newer commits
  (`git log --oneline HEAD..@{u}`), `safe to fast-forward`, and the exact
  `git -C <checkout> pull --ff-only`. Only this case prints a pull command.
- Behind with local changes: the newer commits, `no pull offered` and the changed paths.
- Ahead, or diverged: the counts and `no pull offered`.

No git, no checkout of its own, no upstream branch, no network, a refused login or a timeout
each print one line ending `carrying on`. It always exits `0`, except `2` for an unknown flag.
Without `--check` it does the same. What the agent does with the output:
[phases/scope.md](../phases/scope.md).

### `new <slug> [--lite] [--title "Human title"]`

Creates `<YYYY-MM-DD>.<branch>.<slug>/` with its state file at `1-scope` and `owner:` from
`git config user.name`; scaffolds `docs/project.md` if there is none; regenerates the index.
Without `--lite` the build is made of iterations (`format: 3`); with it, lite (`format: 4`). **The
developer chooses.** Refuses an existing name. `--small` is retired; old flat builds are no
longer created.

### `status [build]`

Read-only. Every build, oldest first, with the iteration in progress and its phase and step
(`01-first 3-code/verify`); an old build adopted by an unfinished one shows as `adopted`. Named,
a build's front matter, documents, sign-offs and open questions.

### `phase <name> [build] [--reopen] [--iteration <name>] [--force]`

Creates the phase document from its template with a navigation header, sets `phase` and `gate`,
resets `status` to `in-progress`, regenerates the index, and prints the phase's model. Entering
`3-code` sets `step: write`; leaving it removes `step`. `3-development` is read as `3-code`.

Refuses while `blocked`, a phase whose predecessors are unsigned, and going back without
`--reopen`. With it, that phase and every later one are unsigned, a reopened code clears
`accepted`, and `reopened:` records it. Refuses retired names (`3-implementation`, `4-testing`,
`5-review`) and any name containing `release`. `--force` overrides and records `forced:`. On a
`small` build it writes no document. `5-publish` refuses until coverage holds (C27).

### `next "<text>" [build]`

Sets `next`. Use it rather than editing by hand.

### `signoff [build] [--phase <name>]`

Runs `check` and refuses on any failure. Records the phase in `signed_off` and the signer
(`git config user.name`) in `signed_off_by`, noting a signer who is not the `owner:`; sets
`status: signed-off` and `next`; regenerates the index. A lite build's sign-off lists every row
recorded as `Not checked: risk accepted (score n)`.

`3-code`, `4-review` and `5-publish` need a clean tree, and on a dirty one record nothing and
print `git`'s output. `3-code` records `HEAD` as `accepted:`. `5-publish` completes the build
and tags it `build/<name>` (and each adopted build), warns when not on the brief's `main`, and
prints the `git push <remote> <tags>` command. It never pushes.

### `check [build]`

| Code | Checks |
|---|---|
| C1 | Front matter present; required keys present; values within vocabulary |
| C2 | `build` matches the folder name |
| C3 | `updated` is a real date, not in the future |
| C4 | `gate` and `next` are non-empty |
| C5 | `signed_off` is consistent with `phase` |
| C6 | Every signed-off phase and the current phase has its document |
| C7 | Requirement ids unique, in the section matching their letter, with text; at least one Must |
| C8 | **The Won't-have section exists and is not empty**; no destination is another build |
| C9 | The design mentions every Must id |
| C10 | **The design holds at least one evidence block** |
| C11 | Every `O<n>` is declared in the state file; every `blocked_on` id exists |
| C12 | No `TODO` or `TBD` in a signed-off phase's document |
| C13 | A complete build has its tag |
| C14 | The brief exists; `delivery` and `merge` are known words |
| C15 | Every markdown link in the build resolves |
| C16 | A test command is recorded once code starts |
| C17 | In code, every Must has a row in the acceptance table with a real verdict |
| C18 | A recorded `accepted` commit exists (not checked under `merge: squash` or `rebase`) |
| C19 | Every signed-off and current phase document has an **Edit log** with a dated entry |
| C20 | In review, **Final acceptance** has real verdicts and **Next steps** is written |
| C21, C23 | Retired with versions |
| C22 | Format 2 on: every M, S and C row has **Accepted by**, and **Agreed** is a date or `fix` |
| C24 | Format 2 on, from review: **Requirements met** has a row for every requirement, with a real verdict now |
| C25 | Format 2 on, in publish: everything review owes to publish has a **Delivery test** row with a real result |
| C26 | Every command the brief records resolves on this machine (`manual: …` is never looked for) |
| C27 | Builds of iterations, in publish: every M, S and C is in the `takes` of an iteration whose review is signed off, with a passing verdict now |
| C28 | Builds of iterations: at most one iteration in progress, named by the build's `iteration:`; no two iterations share a number |
| C29 | Builds of iterations: every id in `takes` is an M, S or C in `1-scope.md` |
| C30 | Every `adopted:` build is an old flat build here, not abandoned, review signed off, adopted once; `published_by:` names its adopter |
| C31 | Lite builds: every rated-check table rates each row 1 to 3 for likelihood and impact with the *Who* the rating gives; the design has a row for every Must; from code on, every row has a result its *Who* allows |
| C32 | No document in the build holds a merge conflict marker |
| C33 | No phase or state document is empty; in a build of iterations or a lite build, no phase document lacks its template's last heading (it was cut short) |
| C34 | Every requirement id the scope has held is still in it, or a dated **Edit log** line names it |

**By kind.** In a build of iterations the scope's checks (C7, C8, C22) run on `1-scope.md`, and
each iteration is held to its own design (C9, C10, over its `takes`), acceptance (C17), review
(C20, C24) and edit logs. In a lite build every check runs on the build's own documents for each
phase reached; C8 also refuses a later iteration, there is no C22, and C20 accepts
`None: review changed nothing.` unless an issue reads *Fixed*.

**Real verdicts.** Blank, `pending` and `not yet run` are refused everywhere; outside old flat
builds so are "Awaiting…", "not run" and "waits…". In *Owed to publish*, anything but a dash is
owed. HTML comments, fenced blocks and inline code are stripped before checking.

**Completeness checks** (C7–C10, C16, C17, C19, C20, C22, C24, C25, C27, C31) fail by design
while a phase is in progress: `signoff` enforces them, the `Stop` hook ignores them while a phase
is `in-progress` or `blocked`. **C26** is about the machine, not the work: reported, never
blocked on by the hook. An abandoned build is held to C1–C6, C11–C15 and C18 only.

**Damage** (C33, C34) is a bad write, not unfinished work, so the hook blocks on it in any
phase. While a document is damaged the completeness checks are left out, because they would
read the loss as sections still to write; an empty `0-build.md` is reported alone. The fix is
to restore the document from git or from the session that wrote it, never to write new
content. For C34, `check` adds each scope's ids to an untracked list,
`europa/requirement-ids/<build>.json` in the repository's git folder. An id is reported only
once that list has seen it. Deleting the list forgets only ids already gone; the next `check`
records the scope as it stands.

### `evidence [--build <build>] <command…>`

Runs the command through bash from the repository root and appends it and its output verbatim
under `## Evidence` in the current phase document. `--build` must come first. A non-zero exit is
recorded. Output over 60 lines is truncated with a count.

### `index`

Regenerates `docs/development/README.md` and every navigation header from the state files,
rewriting only the fenced regions (`<!-- europa:nav -->`, `<!-- europa:index -->`; old
`pipeline:` and `gravity:` fences are read). Two branches that both changed builds conflict there
on merge: `resolve` settles it.

### `promote [build] [--slug <slug>]`

Turns a lite build into a build of iterations. **The developer decides.** Refuses a build that is
not lite, and one whose code has started (phase past design, or a `3-code.md` exists).

- `1-scope.md` stays. Its rows gain *Agreed*: `with the scope` if the scope was signed off, else
  `proposed`. It gains an empty *Iteration plan*, and lite template prompts still present word
  for word become the full template's.
- In design, `2-design.md` moves into `01-<slug>/` (the build's slug unless `--slug`) with a new
  `0-iteration.md` in `2-design` and an empty `takes:`. A signed-off design is unsigned. The build
  moves to `iterating`.
- Each changed document gets a dated edit-log line, and the state file a *what changed* line.
  Nothing is committed: run `git` after.

### `iteration new <slug> [build] [--title "Human title"]`

Creates `<NN>-<slug>/` with `0-iteration.md` and `2-design.md`, named in the build's
`iteration:`. Refuses before the scope's sign-off, in publish, and while another iteration is in
progress.

### `iteration adopt <old build>... [build]`

Takes old flat builds whose review is signed off as finished iterations, recorded in
`adopted:`; their folders stay. Refuses before the scope's sign-off, in publish, and a build
already adopted elsewhere. The adopter's publish sign-off signs off, records `published_by:` in,
and tags each one.

### `abandon [build] [--iteration <name>] [--dry-run] [--keep <path>]... [--include-shared]`

Rolls back every file changed since the work began (from the parent of the commit that added its
state file), except documentation (under `docs/` or `.md`), `--keep` paths, and **shared** files
also changed by a merged commit or another author (unless `--include-shared`). Stages the
rollback without committing, sets `status: abandoned` and `next`, records `rolled_back:`.
`--dry-run` only lists. Refuses a dirty tree, a complete build and a finished iteration.

### `candidates [build] [--all]`

Read-only. Quotes what the last finished build (or, with `--all`, every one) left: unsettled
Won't-have rows, review issues sized outside the build, and review's next steps.

### `history <path|word>... [--build <build>]`

Read-only. Every earlier build that changed a file whose path contains a term, or whose
documents name one, case ignored, newest first by its latest commit. A file term is looked for
in documents by its name alone. A build's files are those changed outside `docs/development`
from the first commit of its folder to its `accepted:` commit, or its folder's last commit while
it has none; builds that ran side by side can show each other's files. For each build it prints
the folder, where it stands, its title, up to five matching files, and each document that names
a term with the number of lines that do. It leaves out the build asking: the current build, or
the one named with `--build`.

### `format [build] [--upgrade] [--dry-run]`

Old flat builds: known sections into template order, renamed headings renamed, missing required
sections added with `_Not recorded: added by europa format._`. Text is never changed.
`--upgrade` also sets the current format. See [migration.md](migration.md).

### `project [fact]`

Prints a fact from `docs/project.md`, or all of them: `stack`, `test`, `build`, `lint`,
`delivery`, `deploy`, `publish`, `main`, `merge`, `commits`, `docs`, or any other two-column row.
Defaults for a dash: `delivery` is `distribute` if `publish` is recorded, else `none`; `merge` is
`merge`; `commits` is best practice ([actions/git.md](../actions/git.md)).

### `git`

Was `suggest`, which still runs; the old `--build` and `--all` are ignored.

Read-only: it reads git through `gitread.py`, which allows only `status`, `log`, `diff`,
`rev-parse`, `ls-files` and `show`. Prints the repository root, the message form (the brief's
`commits` fact, else best practice; history is never copied), and every pending file with its
state: modified, new, deleted or renamed, staged or part staged. Files kept out of every commit
are listed apart, with the reason: may hold secrets (judged by name; never opened), run-time
output (with the `.gitignore` entry), large or binary, or a build another developer owns. It
never groups files or writes a message: the agent does, from the diff. The method:
[actions/git.md](../actions/git.md).

### `resolve [--dry-run]`

During a merge, rebase or cherry-pick that stopped on conflicts. For each conflicted document
in `docs/development/` and the brief, it reads git's three versions (`ls-files -u`, `show
:N:`), merges them section by section, and writes the result to the working tree. Settled
without judgement: generated regions; *Edit log* and *What changed during …* (both sides'
entries, dated ones by date); *Evidence* (both sides' blocks); front matter key by key
(`updated` takes the later date; the keys that record a gate are one decision); table rows
keyed by their first cell; whatever `git merge-file` merges cleanly. What is left keeps
conflict markers around just the part in dispute. A file with no markers left, or changed since
the merge, is never rewritten, so it can be run again. With nothing left, it runs `index`. It
never stages or commits: it prints the `git add`. Other conflicted files are listed as code.
The `Stop` hook stays silent while git has unmerged paths. The method:
[actions/resolve.md](../actions/resolve.md).

### `id [--parse <build>]`

Read-only. Explains an old flat build's `<INITIALS><YYMMDD>.<BRANCH>.<NN>` id.

### `hook --install | --uninstall | --status`

Registers the gate as a `Stop` hook in `~/.claude/settings.json`, once per machine. It is silent
in repositories with no builds, enforces only the current user's builds (and ownerless legacy
ones), skips completeness checks in progress, never blocks on C26, and exits 0 on any internal
error so it can never trap a session.
