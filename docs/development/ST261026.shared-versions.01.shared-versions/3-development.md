# Build ST261026.shared-versions.01 — Phase 3: Development

<!-- pipeline:nav -->
> **Build ST261026.shared-versions.01 — Builds that go live together** · Phase 3 of 5 · signed off
> [← Design](2-design.md) · [State](0-build.md) · [Review →](4-review.md) · [All builds](../README.md)
<!-- /pipeline:nav -->

## Stack and tooling

The project's existing stack, from `docs/project.md`: Python 3 standard library and Markdown.
Nothing was scaffolded.

| Task | Command |
|---|---|
| test | `python3 -m unittest discover -s pipeline/scripts/tests` |
| try the new code | `pipeline/scripts/pipeline <cmd>` in the worktree, never the copy under `~/.claude/skills` |

## Features

| Feature | Requirements | Status |
|---|---|---|
| 1. Go-live precheck against real git | M7, M8, M11 | accepted |
| 2. A build waits for its version | M3, M9, S2 | accepted |
| 3. Joint sign-off, the lone-build precheck, and builds already in publish | M1, M5, M6, M7, M8, S5 | accepted |
| 4. `VERSIONS.md` and moving between versions | S1, S3, S4, M2 | accepted |
| 5. Documents and regression | M10, M9, M4 | accepted |
| 6. Renaming a version | S6 | accepted |

## Acceptance — requirement by requirement

| # | Requirement | Demonstrated by | Verdict |
|---|---|---|---|
| M7 | Go-live refused while a build going live is unmerged or in an earlier phase | `TestPrecheckRules`, `TestVersionCommand`; scratch run in Evidence, lone build in `TestLoneGoLive` and Evidence; developer judged the C28 message | Pass |
| M8 | Every other open build in the go-live commit named, until acknowledged | `TestPrecheckRules`, `TestVersionCommand`; scratch run in Evidence, lone build in `TestLoneGoLive` and Evidence; developer judged the C29 message | Pass |
| M11 | `pipeline version <v>` lists members, creates the document, runs the precheck | `TestVersionCommand`; scratch run in Evidence | Pass |
| M3 | A reviewed build, merged or not, waits in publish with its own status, never shown finished | `TestWaiting`; scratch run in Evidence: `next` and `status` with no build named, hook silent, sole sign-off refused; developer judged; amended M3 shown on Jupiter's SLT oversight, waiting unmerged | Pass |
| M9 | Single-build publish and existing builds unchanged | The 161 original tests pass unmodified (full suite 233); `pipeline check` on Jupiter identical from the live and the new code, Evidence | Pass |
| S2 | `status` shows a version's readiness and what holds it | `TestWaiting`; scratch run in Evidence; developer judged the readiness line | Pass |
| M1 | Builds share a version; a tagged version refuses a newcomer | `TestJointSignoff`; joint sign-off in Evidence | Pass |
| M4 | One version document with one combined go-live checklist | Two-build demo version written under the updated `pipeline-publish`: scratchpad `m4-demo/docs/development/versions/2026-11-02.md` | Pass |
| M5 | Every member's owed live check has a result before the version signs off | `TestJointSignoff`; refusal on C25 in Evidence | Pass |
| M6 | One sign-off completes every member and tags all at the go-live commit | `TestJointSignoff`; `git tag --points-at HEAD` in Evidence | Pass |
| S5 | `pipeline format` moves a deploy build already in publish onto the go-live checks | `TestFormatMovesPublishAcross`; dry run on Jupiter's SLT oversight in Evidence, nothing written | Pass |
| S6 | Version rename, and the sign-off refusing an unrenamed working name in a deploy project | `TestRenameVersion`, `TestWorkingNameGuard`; rename and sign-off in Evidence | Pass |
| M2 | A deploy project names versions by its scheme, for example a date | `TestDeploy.test_a_deployed_version_needs_no_stage`, dated versions throughout `TestJointSignoff`; `reference/versioning.md` read with M10 | Pass |
| S1 | `VERSIONS.md` lists each version's members by shared value, with its state | `TestVersionsByValue`; tables in Evidence | Pass |
| S3 | A member that slips leaves its version and the rest go live without it | `TestVersionsByValue`, `TestVersionCommand`; table after the slip in Evidence | Pass |
| S4 | The same flow serves a project that distributes, stages agreed | `TestDistributedVersion` runs every joint sign-off test for a distributable; stage refusal in Evidence | Pass |
| M10 | Every Must tested; skills, references and templates match the behaviour | Full suite; `pipeline/SKILL.md`, `pipeline-publish/SKILL.md`, `reference/dispatcher.md`, `reference/state-file.md`, `reference/versioning.md`, `templates/version.md`, `templates/5-publish.md` | Pass |

## Manual checks

| # | Check | How | Result |
|---|---|---|---|
| MC1 | The `Stop` hook stays silent on a waiting build and blocks on C27 | `hooks/gate.py` from the worktree with Claude Code's payload shape (`{"cwd": …}`): a scratch repo (feature 2 Evidence), then Jupiter's SLT oversight set waiting, silent | Pass with a limit: not in a live session, because the installed hook runs the copy in `~/.claude/skills` until publish; developer agreed it is proven live at publish |
| MC2 | No `docs` skill appears once `docs/` is on `main` in `~/.claude/skills` (R2) | Fresh session after the developer merges and pushes | Not exercised: needs publish; developer agreed it is proven in publish's live check |
| MC3 | Jupiter's `pipeline check` reports what it did before | Live and new dispatcher run read-only in Jupiter, output diffed, Evidence | Pass: identical, SLT oversight ok, Jupiter tree untouched |

## Feedback and triage

| Feedback | Decision | Where |
|---|---|---|
| Go-live may not be the prechecked commit | No change: TeamCity builds from `master`, so the tip of `main` is what goes live; joint sign-off re-runs the precheck against the tip then | Developer, 2026-10-26 |
| Lone `version: none` build has the same stray blind spot | Requirement changed: M7, M8 cover every go-live; lone build checked at its own sign-off | [1-requirements.md](1-requirements.md) M7, M8 |
| Builds already in publish should move to the new process | Requirement changed: W6 moved to Should as S5, `pipeline format` adds the section | [1-requirements.md](1-requirements.md) S5 |
| Jupiter test: format also collapses double blank lines between sections | Kept: format's existing rule, whitespace only | Developer, 2026-10-26 |
| Jupiter test: next builds share `teacher-dashboard`, merged together | Requirement changed: M3 lets a build wait before merge; precheck checks merge at go-live | [1-requirements.md](1-requirements.md) M3 |
| Jupiter test: go-live date unknown when the version is named | Requirement added: S6, working name renamed to the date at go-live | [1-requirements.md](1-requirements.md) S6 |
| Jupiter test: the installed (old) skills reject `awaiting-version` (C1), so the live hook blocks every Jupiter turn | Do now: state-file reference says to update skills before a build first waits; this build's publish checklist puts the skills live before Jupiter adopts the status | `reference/state-file.md`; publish checklist |
| A forgotten rename would tag and use up the working name | Requirement changed: S6 gains C31, `--keep-name` for non-date schemes | [1-requirements.md](1-requirements.md) S6 |
| Where a lone build acknowledges a stray | `5-publish.md` gains an optional *Also in this commit* section, same columns and rule; `pipeline format` adds it to a deploy build already in publish (S5) | Feature 3, built |
| Note in `VERSIONS.md` when a build moves version? | No: the table shows the present; the move is a dated line in the build's state file and the old version document's edit log, by the agent (feature 5 docs) | Developer, 2026-10-26 |
| Which version scheme for deployed projects | A working name until the go-live, then renamed to the go-live date, `2026-11-02`; `.2` for a second the same day | Feature 5: `reference/versioning.md`; S6; Jupiter's `VERSIONS.md` at publish |

## How it works

Start at `versions.py`, then `gitread.builds_at`, then `cmd_version.py`.

- **`versions.py` is pure.** `precheck(version, builds, at_commit, document, commit)` takes the
  working tree's state files, the state files as they stand in the go-live commit and the version
  document's text, and returns `(code, message)` problems. No git, no files: `TestPrecheckRules`
  runs it on dicts.
- **Merged means "its state file is in the go-live commit" (research R1).** `gitread.builds_at`
  reads `docs/development/<build>/0-build.md` out of the commit's tree, so a squash or rebase
  merge, which breaks branch and ancestry checks, reads the same as a merge commit.
- **A stray is a build that is unfinished in the commit, not a member, and not finished or
  abandoned in the working tree.** Builds of other versions count as strays.
- **The precheck always runs**, not only once every member waits. A member still in
  development is reported as C28 with its phase, which answers "what is holding this version"
  in one call; a refusal needs no second command.
- **`awaiting-version` and `model.WAITING` arrive with feature 1**, because the precheck reads
  the status. Feature 2 adds C27, the guess, the gate and the sign-off refusal.
- **A waiting build gives way in the guess.** `layout.current_build` tries every unfinished
  build, then the developer's own, then each again without waiting builds, and takes the first
  pool of exactly one. A lone waiting build is still the guess.
- **A member never signs off publish alone.** `signoff` refuses `5-publish` for a waiting build,
  or while another unfinished build names the same version, and names `--version`. A version
  with one member that is not waiting signs off as before (M9).
- **The hook treats `awaiting-version` as mid-phase**, so a live check still to come does not
  block a turn; C27 is bookkeeping, so a waiting build outside publish does.
- **`signoff --version <v>` is one transaction.** It gathers every problem first (precheck
  against the go-live commit, C30 on the version document, and `validate` on every member, so
  each member's C25 still holds), refuses on any or on a dirty tree, and only then signs off
  each member and tags. Nothing is half-recorded.
- **Completion is one function.** `_complete` tags a list of builds and the version for both
  the per-build and the joint sign-off; `_record` and `_refuse_dirty` are shared the same way.
- **A build going live alone is prechecked by `check` and again in its own sign-off** when the
  brief says the project deploys: merged with review signed off in the tip of `main`, and every
  other open build there acknowledged in its `5-publish.md` *Also in this commit* table (a small
  build's state file). `check` is where it is named before the go-live; the sign-off comes
  after. Both call `cmd_check.precheck_alone`, which lives in `cmd_check` with `golive_commit`
  so that `check`, `signoff` and `version` share them without a circular import. The hook runs
  `validate` only, so it never reads git for this. A project that distributes has no go-live,
  so it is not prechecked.
- **`pipeline format` brings in one optional section on purpose.** `restructure` takes
  `bring_in`, optional sections added as the template has them (prompts removed) rather than as
  a "not recorded" placeholder, because the table is structure the precheck reads. Only a
  deployed build whose publish is not yet signed off gets *Also in this commit* (S5).
- **`VERSIONS.md` has one row per version value**, in the order versions first appear. Its
  status is *published* once `v<version>` is tagged, *waiting* once every unfinished member
  waits, else *planned*. A `version: none` build still rides with the next versioned build, so
  tables written before this build read the same. A version's stage is the first member's; the
  precheck refuses members that disagree (C28), since a distributable is one package.
- **M4 is accepted in feature 5.** The template gives the version one checklist; whether the
  agent combines two builds' steps and rollbacks properly depends on the `pipeline-publish`
  skill's instructions, which feature 5 writes.
- **The version document is scaffolded in feature 1, not feature 3,** because C29 reads its *Also in
  this commit* table. Feature 3 adds C30 and the joint sign-off.

## Known issues

None known.

## Edit log

- **2026-10-26** — feature 1 built test-first: precheck rules, `builds_at`, `pipeline version`,
  version template
- **2026-10-26** — feedback triaged: M7, M8 widened to lone go-lives; date scheme for deploys
- **2026-10-26** — feature 1 accepted; M7, M8 re-agreed; lone-build stray table goes in 5-publish.md
- **2026-10-26** — feature 2 built test-first: C27, guess, gate, sole sign-off refused, status readiness
- **2026-10-26** — feature 2 accepted; raw status kept in the STATUS column
- **2026-10-26** — feature 3 built test-first: joint sign-off, C30, lone-build precheck; empty stage brackets fixed
- **2026-10-26** — feature 3 judged: M1, M5–M8 pass; W6 moved to S5
- **2026-10-26** — S5 built: format brings the stray table to deploy builds in publish; M4 moved to feature 5
- **2026-10-26** — S5 agreed and accepted; feature 3 accepted
- **2026-10-26** — feature 4 built test-first: VERSIONS.md by version value, stage agreement
- **2026-10-26** — S1, S4 accepted
- **2026-10-26** — S3 accepted: moves recorded in history, not in VERSIONS.md; feature 4 accepted
- **2026-10-26** — feature 5: skills, references, templates updated; Jupiter check identical; M4 demo version written
- **2026-10-26** — testing on Jupiter: format run on SLT oversight; M3 amended, waiting before merge
- **2026-10-26** — S6 built test-first: version rename; scheme is a working name, then the go-live date
- **2026-10-26** — Jupiter test: SLT oversight waiting in `teacher-dashboard`; new code clean, old hook blocks on C1
- **2026-10-26** — C31 working-name guard built test-first; S6 amended
- **2026-10-26** — M3, S6 accepted; MC1, MC2 to be proven at publish (developer)
- **2026-10-26** — M4, M10 accepted; S6 re-agreed; publish skill: rewrite sentences after a rename
- **2026-10-26** — review: How it works follows review's fixes (lone precheck in check, small build)

## Evidence

```console
$ bash /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/f1-scratch.sh 2>&1 | grep -v 'Squash commit'
--- pipeline version 2026-11-02
  C28  T261026.main.02.beta is not in 59a8875: its state file is not there, so it is not merged to the branch going live
  C29  T261026.main.03.stray is in 59a8875 but not in version 2026-11-02, and the version document's Also in this commit table has no row for it
created docs/development/versions/2026-11-02.md
  T261026.main.01.alpha                         waiting
  T261026.main.02.beta                          waiting
go-live commit: 59a8875 (tip of main); git fetch first: this reads the local branch
```

```console
$ bash /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/f2-scratch.sh 2>&1
--- pipeline next "draft the requirements"  (no build named)
next: draft the requirements
exit 0
--- pipeline status
BUILD                   PHASE           STATUS            BLOCKED  NEXT
TD261026.main.01.alpha  5-publish       awaiting-version  -        wait for version 2026-11-02
TD261026.main.02.beta   1-requirements  in-progress       -        draft the requirements
version 2026-11-02: 1 of 2 waiting; held by TD261026.main.02.beta in 1-requirements (in-progress)
exit 0
--- Stop hook
exit 0
--- pipeline signoff TD261026.main.01.alpha
version 2026-11-02 is shared with TD261026.main.02.beta, so it goes live and is signed off with the whole version: pipeline signoff --version 2026-11-02
exit 1
--- the waiting build moved back to 3-development: hook
Pipeline gate: the bookkeeping does not match the work.
  TD261026.main.01.alpha  C27  awaiting-version is only for a build in 5-publish; this one is in 3-development

Fix these, or set PIPELINE_GATE=off for this session.
exit 2
```

```console
$ python3 /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/f3-scene.py 2>&1
=== shared version, scratch repo /var/folders/b8/jhygkfbs4md1kgxsp_s60fkh0000gq/T/tmpzyttyj8y

$ pipeline version 2026-11-02
  T261026.main.01.thing                         waiting
  T261026.main.02.second                        waiting
go-live commit: 0b1ee24 (HEAD); git fetch first: this reads the local branch
precheck clean: version 2026-11-02 can go live
(exit 0)

$ pipeline signoff --version 2026-11-02
cannot sign off version 2026-11-02: 1 problem
  C25  T261026.main.01.thing: review owes M1 to publish, but the live check has no row for it
(exit 1)

$ pipeline signoff --version 2026-11-02
signed off 5-publish: T261026.main.01.thing
signed off 5-publish: T261026.main.02.second
tagged build/T261026.main.01.thing
tagged build/T261026.main.02.second
tagged v2026-11-02
push the tags: git push origin build/T261026.main.01.thing build/T261026.main.02.second v2026-11-02
tags are not releases: making a GitHub Release from a tag is the developer's act
(exit 0)

$ git tag --points-at HEAD
build/T261026.main.01.thing
build/T261026.main.02.second
v2026-11-02

$ pipeline status
BUILD                   PHASE      STATUS      BLOCKED  NEXT
T261026.main.01.thing   5-publish  signed-off  -        build complete
T261026.main.02.second  5-publish  signed-off  -        build complete
(exit 0)

=== build going live alone, scratch repo /var/folders/b8/jhygkfbs4md1kgxsp_s60fkh0000gq/T/tmptr8h3xdi

$ pipeline signoff T261026.main.01.thing
cannot sign off: 1 problem
  C29  T261026.main.02.third is in 548eb0e but not going live with T261026.main.01.thing, and the Also in this commit table has no row for it
(exit 1)

$ pipeline signoff T261026.main.01.thing
signed off 5-publish
tagged build/T261026.main.01.thing
push the tags: git push origin build/T261026.main.01.thing
tags are not releases: making a GitHub Release from a tag is the developer's act
(exit 0)
```

```console
$ cd /Users/sturner/Projects/GitHub/Jupiter && /Users/sturner/Projects/GitHub/pipeline-skills/pipeline/scripts/pipeline format ST261021.teacher-dashboard.01.slt-oversight --dry-run && git status --short
docs/development/ST261021.teacher-dashboard.01.slt-oversight/5-publish.md: added ## Also in this commit
dry run: nothing written
```

```console
$ python3 /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/f4-scene.py 2>&1
=== VERSIONS.md: one, two, three; one and three in 2026-11-02, two in 2026-12-01

| Version | Stage | Builds | Tag | Status | Date |
|---|---|---|---|---|---|
| 2026-11-02 | — | [T261026.main.01](T261026.main.01.one/0-build.md), [T261026.main.03](T261026.main.03.three/0-build.md) | — | planned | — |
| 2026-12-01 | — | [T261026.main.02](T261026.main.02.two/0-build.md) | — | planned | — |

=== three slips: version 2026-12-01; one waits for 2026-11-02

| Version | Stage | Builds | Tag | Status | Date |
|---|---|---|---|---|---|
| 2026-11-02 | — | [T261026.main.01](T261026.main.01.one/0-build.md) | — | waiting | — |
| 2026-12-01 | — | [T261026.main.02](T261026.main.02.two/0-build.md), [T261026.main.03](T261026.main.03.three/0-build.md) | — | planned | — |

=== distributed version, one member alpha, one beta
$ pipeline signoff --version 2026-11-02
cannot sign off version 2026-11-02: 1 problem
  C28  version 2026-11-02's members disagree on stage: T261026.main.01.thing alpha, T261026.main.02.second beta
(exit 1)
```

```console
$ cd /Users/sturner/Projects/GitHub/Jupiter && ~/.claude/skills/pipeline/scripts/pipeline check > /tmp/live.txt 2>&1; echo "live exit $?"; /Users/sturner/Projects/GitHub/pipeline-skills/pipeline/scripts/pipeline check > /tmp/new.txt 2>&1; echo "new exit $?"; diff /tmp/live.txt /tmp/new.txt && echo 'identical output'; cat /tmp/new.txt; git status --short | wc -l
live exit 0
new exit 0
identical output
ST261021.teacher-dashboard.01.slt-oversight: ok
       0
```

```console
$ python3 /private/tmp/claude-503/-Users-sturner-Projects-GitHub-Jupiter/112d378b-c552-4e77-b839-545596334a5c/scratchpad/s6-scene.py 2>&1
=== scratch repo /var/folders/b8/jhygkfbs4md1kgxsp_s60fkh0000gq/T/tmpnqp1z4al

$ pipeline version teacher-dashboard --rename 2026-10-29
T261026.main.01.thing: version teacher-dashboard -> 2026-10-29
T261026.main.02.second: version teacher-dashboard -> 2026-10-29
moved docs/development/versions/teacher-dashboard.md -> docs/development/versions/2026-10-29.md
relinked docs/development/T261026.main.01.thing/5-publish.md
renamed version teacher-dashboard -> 2026-10-29
(exit 0)

$ grep Builds included 5-publish.md
| Builds included | [version](../versions/2026-10-29.md) |

$ pipeline signoff --version 2026-10-29
signed off 5-publish: T261026.main.01.thing
signed off 5-publish: T261026.main.02.second
tagged build/T261026.main.01.thing
tagged build/T261026.main.02.second
tagged v2026-10-29
push the tags: git push origin build/T261026.main.01.thing build/T261026.main.02.second v2026-10-29
tags are not releases: making a GitHub Release from a tag is the developer's act
(exit 0)
```

```console
$ python3 -m unittest discover -s pipeline/scripts/tests 2>&1 | tail -3
Ran 233 tests in 55.347s

OK
```
