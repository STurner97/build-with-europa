# The dispatcher

`~/.claude/skills/pipeline/scripts/pipeline <command>` — bookkeeping only; it never writes
content. Every command prints what it changed, one line each, and names every file it created or
updated by its path from the repo root, so the agent can link it. Exit codes: 0 success, 1 a
validation failure, 2 a usage error. Python 3 standard library only.

The developer never needs to type one: they start each step with a slash command, and the agent
runs these.

## Versions

### `version new <name> [--small]`

Starts a version on the current branch: `docs/development/<name>/version.md`, from the standard
or small template, recording the branch and the owner (`git config user.name`). Refuses:

- a second version in progress on the branch (C27); an approved version waiting to go live may
  sit beside one in progress;
- a name already used by a folder here, by `v<name>` as a tag, or by a version on any branch this
  clone knows (`git fetch` first on a team);
- a name that is not lowercase words joined by hyphens.

Scaffolds `docs/project.md` if there is none.

### `version rename <new> [<version>]`

Renames a version until it is live: the folder moves, the front matter and title follow. Links
inside the version are relative, so nothing else changes.

### `version [show] [<version>]`

The version's type, branch and state, each build's readiness, open scope rows, and — once the
approval is committed — the command to merge it: `git merge <commit>`.

## Builds

### `new <build-name> [--title "…"]`

Starts a build in the current version: `docs/development/<version>/<NN>-<build-name>/`, numbered
in order within the version, with its state file and `1-requirements.md`. Refuses with no version
in progress, and in a small version.

### `phase <name> [build] [--force | --reopen]`

Advances a build to `1-requirements`, `2-design`, `3-development` or `4-review`, creating the
document and printing the phase's model. Refuses an unsigned predecessor (`--force` skips it and
records `forced:`), a blocked build, and going backwards without `--reopen`, which unsigns that
phase and every later one and clears `accepted:`. Refuses `5-publish` and any name ending in
`release`.

### `phase publish [version]`

Moves the version to its publish step. Refuses while any build in it is unreviewed, and for a
small version.

## Gates

### `signoff [build | version]`

Records the developer's sign-off at the current gate, refusing on any `check` failure, and prints
the ✅ banner: who signed, at which commit, and the next slash command and model. With no target,
it is the version when the version is at a gate, else the current build.

| Gate | Also |
|---|---|
| A build's phase | Review refuses a dirty tree and records `accepted:` (HEAD) |
| A version's publish, or a small version | Refuses a dirty tree; runs the precheck on HEAD; records `approved:` (HEAD); the version's step becomes `live` |
| A version's live | Requires the approval merged into the brief's `main`; tags `v<name>` on the commit where it arrived there (the merge, or the approval itself after a fast-forward), never HEAD; records `live:` |

### `check [build | version]`

Validates everything below. A clean check of something at `status: awaiting-signoff` prints the
🚦 banner, which the agent quotes verbatim.

## Others

| Command | Use |
|---|---|
| `status [version \| build] [--all]` | The tree for this branch: versions, then builds, with `next`. `--all` reads every local and remote branch's tip through git |
| `next "<text>" [build \| version]` | Set the immediate next action |
| `evidence <command…>` | Run under bash and append the command and its verbatim output, exit status included, to the current document: the build's phase document, or `version.md` at publish and in a small version |
| `suggest [--build <build or version>] [--all]` | Read-only: one suggested commit per concern, in the repo's style. Never commits |
| `abandon [build] [--dry-run] [--keep <path>] [--include-shared]` | Stop a build: keep its documents, stage the rollback of its code |
| `abandon <version>` | Close a version once its unfinished builds are abandoned |
| `format [build \| version] [--dry-run]` | Bring documents to the templates' layout without changing a sentence |
| `format --upgrade [<old build> --version <name>]` | Move a build from before versions into a version (see [migration.md](migration.md)) |
| `index` | Regenerate navigation headers and each version's *Builds* list |
| `project [fact]` | Read a fact from `docs/project.md` |
| `hook --install \| --uninstall \| --status` | The Stop hook, once per machine |

## The go-live precheck

Run by `check` at publish and by both version sign-offs. It reads git, not the working tree:

| Code | Means |
|---|---|
| C28 | A build is not reviewed, or its review is not in the commit; at live, the approval is not committed, or not in `main` |
| C29 | An unfinished build of another version is in the commit going live, without an *Also in this commit* row giving a reason and a dated agreement |
| C30 | The version's scope has an open row, or its go-live checklist, release notes, rolling back or (at live) what went live is empty, or its edit log has no dated entry |
| C32 | An earlier version on the branch is approved but not live yet |
| C25 | A requirement a build owes to go-live has no row in *Live checks*, or, at live, no result |

## Every check

| Code | Checks |
|---|---|
| C1 | Front matter present, keys and values valid, written to the current format |
| C2 | `build:` or `version:` matches its folder |
| C3 | `updated` is a date, not in the future |
| C4 | `gate` and `next` are not empty |
| C5 | Signed-off phases are consistent with the current one |
| C6 | Each signed-off and current phase has its document |
| C7, C8 | Requirements: ids in the right sections, a Must, a Won't-have |
| C9, C10 | Design mentions every Must and holds an evidence block |
| C11 | Every `O<n>` referenced is declared; `blocked_on` names declared questions |
| C12 | No `TODO`/`TBD` in a signed-off document |
| C13 | A version signed off as live has its tag |
| C14, C16, C26 | The brief exists, its facts are valid, commands resolve on this machine (C26), a test command once development starts (C16) |
| C15 | Links resolve |
| C17 | Every Must has a real UAT verdict |
| C18 | `accepted:` is a commit |
| C19 | Each phase document has a dated edit-log entry |
| C20 | Review has a final acceptance with verdicts, and next steps |
| C22 | Every requirement says how it is accepted, and is agreed |
| C24 | Review's *Requirements met* has a verdict for every requirement |
| C27 | One version in progress per branch |
| C33 | Written by newer skills than these: update your skills (never blocks the hook) |

The Stop hook blocks only on bookkeeping while a step is in progress, ignores C26 and C33, and
leaves other owners' work to them. When nothing blocks but this developer's work awaits sign-off,
it shows a 🚦 system message.
