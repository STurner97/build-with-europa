# Build ST261026.shared-versions.01 — Phase 2: Design

<!-- pipeline:nav -->
> **Build ST261026.shared-versions.01 — Builds that go live together** · Phase 2 of 5 · signed off
> [← Requirements](1-requirements.md) · [State](0-build.md) · [Development →](3-development.md) · [All builds](../README.md)
<!-- /pipeline:nav -->

## Part 1 — Research

The scripts behind the first two evidence blocks are kept in [research/](research/), so the
results can be reproduced: `research/r1-merge-detection.sh` and `research/r3-two-builds.sh`.

### R1 — How to tell a build's code is in a given commit

**Finding: read the build's state file as it stands in that commit.** The first evidence block
merges a build's branch into `main` three ways and tests three signals:

| Signal | merge | squash | rebase |
|---|---|---|---|
| The branch shows in `git branch --merged main` | yes | no | no |
| The `accepted:` commit is an ancestor of `main` | yes | no | no |
| `main` holds the build's state file, showing `4-review` signed off | yes | yes | yes |

The branch named in a build's id is weaker still. It is the branch the build *began* on, not a
branch of its own: the R3 evidence block shows two builds, `TD261026.main.01` and `.02`, both
on `main`. A forge also deletes the branch after a squash or rebase merge. The state file is
committed with the build's code and travels with it whatever the merge style. Its `signed_off`
line, as of the commit going live, says how far the build had got in that commit.

What it cannot see: code a developer merged without the build's documents. That is outside the
workflow, and M8 says so rather than guessing.

### R2 — Whether a `docs/` folder inside `~/.claude/skills` is safe

**Finding: very probably ignored, though Claude Code's documentation is silent.** The docs page
(code.claude.com/docs/en/skills, fetched 2026-10-26) gives the personal skill path as
`~/.claude/skills/<skill-name>/SKILL.md` and marks `SKILL.md` "(required)". It says nothing
about a folder without one. The live folder already holds `.git` with no `SKILL.md`
(fourth-from-last evidence block: 11 `SKILL.md` files, one per skill), and this session's skill
list shows no skill for it. The residual risk is a stray `docs` entry in the skill list, which
would be harmless. It is checked by hand after publish (see *Manual checks*).

### R3 — Whether waiting builds should count when a build is guessed

**Finding: they must not, or every command asks "which build?".** The R3 evidence block stands
one build in publish and starts a second. `pipeline next`, which guesses the build, then fails:
`several builds in progress (…); name the one you mean`. That would hit a developer every time
a build waits for its version. A waiting build is excluded from the guess whenever another
unfinished build exists. The hook still checks it, but only for bookkeeping, as it does for any
phase in progress.

### R4 — Whether this needs template format 3

**Finding: no.** Every new rule is triggered by something only the new flow creates: the
`awaiting-version` status, a version document, or two unfinished builds naming the same
version. A build that validated before uses none of them. The tagging evidence block shows why
sharing fails today. C21 refuses only a version that is already tagged (`cmd_check.py:530`),
but `signoff` tags `v<version>` as each build completes (`cmd_signoff.py:96–98`). So the first
build to finish locks out the rest. Tagging every member at once removes the conflict without
changing C21. The test baseline before any change is 161 tests, all passing (third evidence
block from the end).

### R5 — Where a version's go-live record lives

**Decision: a version document, `docs/development/versions/<version>.md`, one per version.** It
holds what is shared: the members (a generated list), the combined go-live checklist, what went
live, the release notes, any other builds in the go-live commit, and the rollback. Each member
keeps its own `5-publish.md`, with its own **Delivery test** rows, so C25 runs per build
exactly as now (M5). The member's *What was delivered* and *Rolling back* sections link to the
version document instead of repeating it. Putting everything into one member's `5-publish.md`
was the alternative. It was rejected because it makes one build special, and because
requirement ids collide across builds (both have an M1).

### R6 — What a waiting build's status is called

**Decision: a new status, `awaiting-version`.** Like `awaiting-signoff`, it describes the
current phase: publish's work for this build is done, and it waits for its version to be
delivered. It reads correctly for both delivery types, unlike "awaiting go-live", which suits a
deploy project only. It is valid only in `5-publish`, with a real version and `4-review` signed
off.

## Part 2 — The design

### Core functionality

A build's life does not change until publish. Design plans its version as now. A build planned
to go live with others names the same version as they do (for a deploy project, from the
scheme in `VERSIONS.md`, for example a date).

1. **The build waits.** The build is reviewed and merged by the team's process. In publish, the
   agent writes its `5-publish.md` (its version and its Delivery test rows, results still to
   come) and sets `status: awaiting-version`. The developer can start another build at once.
   Commands that guess the build pass over the waiting one.
2. **The version is assembled.** `pipeline version <v>` lists the version's members and how
   ready each is, and creates the version document if it does not exist. When every member is
   waiting, it runs the **go-live precheck** against the commit that will go live. Every member
   must be merged with its review signed off (M7). Any other unfinished build already in that
   commit is named (M8). The developer either takes it out of the commit or acknowledges it:
   a row under *Also in this commit* with the reason it can go live, agreed by the developer.
   The precheck fails until every stray build is one or the other.
3. **The version goes live.** Only once the precheck passes does the agent give the developer
   the combined checklist from the version document. The developer goes live with the
   project's own publish step.
4. **Every member is proven.** Each member's Delivery test rows get real results (M5).
5. **One sign-off finishes them all.** `pipeline signoff --version <v>` re-runs the precheck,
   validates the version document and every member, signs off `5-publish` for each, and tags
   every `build/<id>.<slug>` and `v<version>` on the commit that went live (M6).

A build that goes live alone (`version: none`, or a version with only itself in it) publishes
exactly as today (M9).

### Technical integration / back end

The stack is the project's and is unchanged: the Python 3 standard library and Markdown. The
dispatcher keeps its shape: one `cmd_*.py` per command, the vocabulary in `model.py`, the
directory shape in `layout.py`.

- **`versions.py` (new): the version logic, kept free of git.** It builds a version from the
  state files: who the members are, how ready each is, the precheck problems, and the rows of
  `VERSIONS.md`. Every function takes plain data (build names and front-matter dicts), so the
  rules are unit tested without a repository.
- **The git seam: one reader interface.** `builds_at(root, commit)` returns `{build: front
  matter}` for every state file in that commit. Its adapter is two read-only git calls:
  `ls-tree --name-only <commit> docs/development/` and `show <commit>:<path>`, both added to
  `gitread.READ_ONLY`. That keeps the guarantee that pipeline never writes to git outside
  `signoff`'s tags. The precheck takes the reader as a parameter, so tests can pass a dict.
- **The go-live commit.** It is the tip of the brief's `main` branch when one is recorded, else
  `HEAD`. The precheck prints the commit and reminds the developer to fetch first, because it
  reads the local branch.
- **`cmd_version.py` (new): `pipeline version <v>`.** It creates the version document from
  `templates/version.md` if there is none, refreshes its generated members list, prints each
  member's phase and status, and runs the precheck once every member is waiting.
- **`cmd_signoff.py`: the joint sign-off.** `--version <v>` runs the precheck and the version
  document's checks, then `validate` on every member. It refuses on any problem or on a dirty
  tree, as now. It then records the `5-publish` sign-off on each member and creates every tag
  at `HEAD`, warning as now when `HEAD` is not the `main` branch. The existing per-build
  completion code becomes a function that both paths call (DRY). A per-build sign-off of
  `5-publish` is refused when the build is `awaiting-version`, or when another unfinished build
  names the same version. It points to `--version` instead, so no member can tag the version
  alone.
- **`layout.current_build`.** When more than one unfinished build is left, waiting builds drop
  out of the guess before it gives up.
- **`cmd_check`.** New codes, each fired only by the new flow:
  - **C27:** `awaiting-version` outside `5-publish`, with `version: none`, or before `4-review`
    is signed off.
  - **C28:** go-live precheck. A member is not waiting, or not merged with its review signed
    off in the go-live commit. For a project that distributes, the members also disagree on
    stage.
  - **C29:** an unfinished build that is not a member is in the go-live commit, and the version
    document's *Also in this commit* table has no row for it, a row with no reason, or a row
    whose Agreed cell is still `proposed` (the same rule C22 applies to requirements).
  - **C30:** the version document has no dated edit log entry, or its *What was delivered* is
    empty, at the joint sign-off.

  C28–C30 are run by `version` and the joint sign-off; the hook treats C27 as bookkeeping.
- **`hooks/gate.py` and `cmd_check.gate`.** `awaiting-version` is checked like `in-progress`:
  bookkeeping only.
- **`cmd_status` and `cmd_index`.** These show the waiting status in words, add one readiness
  line per version with waiting members (S2), and build `VERSIONS.md` by version value (S1).

### Data

- **State file:** one new `status:` value, `awaiting-version`. No new keys: membership is the
  existing `version:` value, so a build leaves a version by changing it (S3). The state-file
  reference documents the new status.
- **Version document:** `docs/development/versions/<version>.md`, from the new template
  `templates/version.md`. Sections:
  - *Members*: generated between `<!-- pipeline:members -->` fences and rewritten by `version`
    and `index`, like the navigation header.
  - *Go-live checklist*
  - *What was delivered*
  - *Release notes*
  - *Also in this commit*: a table, one row per stray build:
    `| Build | Phase in the commit | Why it can go live | Agreed |`. The agent may draft the
    reason, writing Agreed as `proposed`; only the developer's yes turns it into a date.
  - *Rolling back*
  - *Edit log*

  `layout.builds()` reads only folders named like build ids, so `versions/` is never mistaken
  for a build.
- **A member's `5-publish.md`:** the same template. Its Version table's *Builds included* row
  links the version document, and its *What was delivered* and *Rolling back* sections link
  there too.
- **`VERSIONS.md`:**
  - One row per version value, listing every member and the version's state: *planned* (some
    members still being built), *waiting* (every member waiting) or *published* (tagged).
  - Builds with `version: none` still ride with the next versioned build, as now, so existing
    tables do not change.
- **Tags:** `build/<id>.<slug>` for every member, and `v<version>`, all at the commit signed
  off.
- **Upgrade:** none. No format change, and no existing file is rewritten (R4).

### How each requirement is met

| # | Satisfied by |
|---|---|
| M1 | Joint sign-off tags all members at once; per-build `5-publish` sign-off refused while another unfinished build shares the version; C21 unchanged, so a tagged version still refuses a newcomer |
| M2 | Already allowed: C23 needs no stage for a deploy project. `reference/versioning.md` and `pipeline-publish` gain the deploy meaning: a version is the builds that go live together |
| M3 | `awaiting-version` status (C27); `current_build` passes over it; gate treats it as mid-phase; `status`, index and `candidates` show it unfinished, and it gets no tags |
| M4 | Version document with one combined *Go-live checklist*, created by `pipeline version` |
| M5 | Each member's own Delivery test rows, checked by C25 per member inside the joint sign-off |
| M6 | `signoff --version`: one sign-off for every member, all tags at the go-live commit |
| M7 | Go-live precheck C28, reading each member's state file in the go-live commit (R1) |
| M8 | Go-live precheck C29: names every other unfinished build in that commit and requires it acknowledged |
| M9 | New rules fire only for the new flow (R4); full suite unchanged; `pipeline check` on an existing project reports nothing new |
| M10 | Tests per feature below; docs listed in feature 5 |
| M11 | `cmd_version.py`: members and readiness, the version document scaffold, and the precheck |

### Feature plan

| Feature | Requirements | Tests first | Accepted by |
|---|---|---|---|
| 1. Go-live precheck against real git | M7, M8, M11 | `builds_at` on throwaway repos merged by merge, squash and rebase; precheck rules on plain dicts (member unmerged, review unsigned, stray build present, stray acknowledged) | The developer runs `pipeline version` in a scratch repo with one squash-merged member, one unmerged member and one stray build, and judges the messages |
| 2. A build waits for its version | M3, M9, S2 | C27 cases; `current_build` with one waiting and one active build; gate silent on a waiting build; per-build `5-publish` sign-off refused when waiting or when the version is shared | In a scratch repo the developer sets a build waiting, starts another, and runs `pipeline next` and `status` without naming a build |
| 3. The version document and joint sign-off | M1, M4, M5, M6 | Template scaffold and members region; C30; joint sign-off refused on a missing Delivery test result and on a dirty tree; tags all on `HEAD`; every member complete | The developer takes a two-build scratch version through the precheck, the checklist, the delivery rows and `signoff --version`, and checks the tags with `git tag --points-at HEAD` |
| 4. `VERSIONS.md` and moving between versions | S1, S3, S4, M2 | Table by version value with states; `version: none` builds still ride along; a member moved to a later version drops out of the first; a distribute version with a stage mismatch is refused | The developer reads `VERSIONS.md` for a scratch repo with two versions, one member moved between them |
| 5. Documents and regression | M10, M9 | Full suite; the existing 161 tests pass unmodified | The developer reads the updated `pipeline`, `pipeline-publish`, state-file, dispatcher and versioning documents and the templates. Then `pipeline check` from the new code, run read-only in Jupiter, shows nothing new |

### Manual checks

- **The `Stop` hook in a real Claude Code session.** Its input is Claude Code's, not ours. With
  a build waiting in a scratch project, end a turn: the hook stays silent. Set the waiting
  build to `5-publish` with `4-review` unsigned: it blocks on C27.
- **After publish, the skill list (R2).** In a fresh session, confirm no `docs` skill appears
  once `docs/` is on `main` in `~/.claude/skills`.
- **Jupiter, read-only.** Run `pipeline check` in Jupiter from the published copy: SLT
  oversight reports what it reported before.

### What this build retires

- **Positional grouping for named versions.** `_versions_table` groups by value. Positional
  riding stays only for `version: none` builds.
- **The per-build completion block in `cmd_signoff.run`.** It becomes one function shared by
  both sign-off paths.
- **Advice to defer a go-live through "nothing to deliver yet".** `pipeline-publish` sends that
  case to `awaiting-version` instead. "Nothing to deliver yet" stays for a build that genuinely
  delivers nothing.
- **The rule that a deployed service "usually has no version"** (`pipeline/SKILL.md`,
  `pipeline-publish`, `versioning.md`). It becomes: none when it goes live alone, a version
  when it goes live with others.

### Version

| | |
|---|---|
| Target version | none |
| Stage | — |
| Previous version | none: this repository has never recorded a version |
| Why this number | The project deploys (the brief's `delivery`), and goes live alone; the merged commit on `main` is the record |

## Push-back on the requirements

- **C1 should be a Must.** The go-live precheck (M7, M8) and the version document (M4) need a
  command to live in, and `pipeline version <v>` is that command. Agreed by the developer: C1
  moved to Must as M11 (see the requirements edit log).
- **M8 names, and requires an acknowledgement, rather than refusing.** In a project where
  builds are developed on `main`, unfinished builds are always in the go-live commit (R3 shows
  two builds on `main`). A refusal would make publishing impossible there. The design therefore
  names each one and requires a reasoned, developer-agreed row under *Also in this commit*.
  Agreed by the developer, with the reason required.
- **How M8 is gated.** Pipeline cannot stop a manual go-live, so there are three gates, one of
  them hard:
  - **Process:** `pipeline version` fails, and the publish skill withholds the go-live
    checklist, until the precheck passes.
  - **Hard:** `signoff --version` refuses on C29, so nothing is signed off or tagged.
  - **The developer:** an acknowledgement counts only once the developer agrees it.
- **M1 and M2 are mostly true already (R4).** C21 refuses only a tagged version, and C23 needs
  no stage for a deploy project. The real obstacle is per-build tagging. No priority change,
  but both are smaller than they read.

## Edit log

- **2026-10-26** — research R1–R6 with evidence; design, feature plan and push-back written.
- **2026-10-26** — C1 promoted to M11 as agreed; M11 mapped to `cmd_version.py`, feature 1.
- **2026-10-26** — M8 acknowledgement agreed: reason and developer's Agreed cell required
  (C29); precheck withholds go-live checklist; gating set out under push-back.

## Evidence

```console
$ bash /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/r1-merge-detection.sh
merge   branch-merged=1  accepted-is-ancestor=yes  state-file-on-main-shows-review=1
Squash commit -- not updating HEAD
squash  branch-merged=0  accepted-is-ancestor=no  state-file-on-main-shows-review=1
rebase  branch-merged=0  accepted-is-ancestor=no  state-file-on-main-shows-review=1
Automatic merge went well; stopped before committing as requested
```

```console
$ bash /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/r3-two-builds.sh
several builds in progress (TD261026.main.01.waiting-build, TD261026.main.02.next-build); name the one you mean
exit 1
```

```console
$ ls /Users/sturner/Projects/GitHub/Jupiter/docs/development | grep -E '^[A-Z]+[0-9]{6}\.' | cut -d. -f2 | sort | uniq -c
   1 teacher-dashboard
```

```console
$ grep -n 'already tagged\|tags.append\|"git", "-C", root, "tag"' pipeline/scripts/pipeline_lib/cmd_check.py pipeline/scripts/pipeline_lib/cmd_signoff.py
pipeline/scripts/pipeline_lib/cmd_check.py:530:        problems.append(("C21", "v%s is already tagged: a published version is never reused"
pipeline/scripts/pipeline_lib/cmd_check.py:538:        return subprocess.run(["git", "-C", root, "tag", "--list", tag],
pipeline/scripts/pipeline_lib/cmd_check.py:605:        found = subprocess.run(["git", "-C", root, "tag", "--list", tag],
pipeline/scripts/pipeline_lib/cmd_signoff.py:91:            subprocess.run(["git", "-C", root, "tag", tags[0]], check=True)
pipeline/scripts/pipeline_lib/cmd_signoff.py:96:            tags.append(vtag)
pipeline/scripts/pipeline_lib/cmd_signoff.py:98:                subprocess.run(["git", "-C", root, "tag", vtag], check=True)
pipeline/scripts/pipeline_lib/cmd_signoff.py:163:    out = subprocess.run(["git", "-C", root, "tag", "--list", tag],
```

```console
$ python3 -m unittest discover -s pipeline/scripts/tests 2>&1 | tail -3
Ran 161 tests in 30.496s

OK
```

```console
$ ls -a ~/.claude/skills; find ~/.claude/skills -maxdepth 2 -name SKILL.md | wc -l
.
..
.DS_Store
.git
.gitignore
pipeline
pipeline-abandon
pipeline-design
pipeline-develop
pipeline-docs
pipeline-init
pipeline-publish
pipeline-requirements
pipeline-research
pipeline-review
pipeline-signoff
      11
```

```console
$ ls /Users/sturner/Projects/GitHub/Jupiter/docs/development | grep -E '^[0-9]{2}-' | head -5; ls /Users/sturner/Projects/GitHub/Jupiter/docs/development | grep -cE '^[0-9]{2}-'
0
[exit 1]
```
