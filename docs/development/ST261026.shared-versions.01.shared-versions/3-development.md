# Build ST261026.shared-versions.01 — Phase 3: Development

<!-- pipeline:nav -->
> **Build ST261026.shared-versions.01 — Builds that go live together** · Phase 3 of 5 · in progress
> [← Design](2-design.md) · [State](0-build.md) · Review → · [All builds](../README.md)
<!-- /pipeline:nav -->

<!-- This document describes the build AS IT IS NOW. Rewrite sections when they change; do not
     append corrections below them. History goes in one place: the edit log at the end. -->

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
| 2. A build waits for its version | M3, M9, S2 | in acceptance |
| 3. The version document and joint sign-off, and the lone-build precheck | M1, M4, M5, M6, M7, M8 | planned |
| 4. `VERSIONS.md` and moving between versions | S1, S3, S4, M2 | planned |
| 5. Documents and regression | M10, M9 | planned |

## Acceptance — requirement by requirement

| # | Requirement | Demonstrated by | Verdict |
|---|---|---|---|
| M7 | Go-live refused while a build going live is unmerged or in an earlier phase | `TestPrecheckRules`, `TestVersionCommand`; scratch run in Evidence, developer judged the C28 message | Pass for a shared version; lone build in feature 3 |
| M8 | Every other open build in the go-live commit named, until acknowledged | `TestPrecheckRules`, `TestVersionCommand`; scratch run in Evidence, developer judged the C29 message | Pass for a shared version; lone build in feature 3 |
| M11 | `pipeline version <v>` lists members, creates the document, runs the precheck | `TestVersionCommand`; scratch run in Evidence | Pass |
| M3 | A reviewed, merged build waits in publish with its own status, never shown finished | `TestWaiting`; scratch run in Evidence: `next` and `status` with no build named, hook silent, sole sign-off refused | not yet run |
| M9 | Single-build publish and existing builds unchanged | The 161 original tests pass unmodified; full suite 195 | not yet run |
| S2 | `status` shows a version's readiness and what holds it | `TestWaiting`; scratch run in Evidence | not yet run |

## Manual checks

<!-- For code behind a seam that cannot be unit tested. The agent runs every command; the
     developer does only what needs a person -- an in-game action, a look at a screen -- and
     reports what they see. Record real results, never "should pass". -->

| # | Check | How | Result |
|---|---|---|---|

## Feedback and triage

<!-- Every piece of feedback from acceptance testing, and where it went, in caveman rows.
     Actioned now (and how), deferred to the Won't-have list with a destination (W<n>), or a
     requirement changed (amended in 1-requirements.md, set back to proposed until the developer
     re-agrees it). Nothing is built because it was small and you were already there. -->

| Feedback | Decision | Where |
|---|---|---|
| Go-live may not be the prechecked commit | No change: TeamCity builds from `master`, so the tip of `main` is what goes live; joint sign-off re-runs the precheck against the tip then | Developer, 2026-10-26 |
| Lone `version: none` build has the same stray blind spot | Requirement changed: M7, M8 cover every go-live; lone build checked at its own sign-off | [1-requirements.md](1-requirements.md) M7, M8 |
| Where a lone build acknowledges a stray | `5-publish.md` gains an optional *Also in this commit* section, same columns and rule; `pipeline format` does not add it to older builds | Feature 3 |
| Which version scheme for deployed projects | Planned go-live date, `2026-11-02`; `.2` for a second the same day; name kept if go-live slips | Feature 5: `reference/versioning.md`; Jupiter's `VERSIONS.md` at publish |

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
- **The precheck always runs**, not only once every member waits (the design said "once"). A
  member still in development is reported as C28 with its phase, which answers "what is holding
  this version" in one call; a refusal needs no second command.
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
- **The version document is scaffolded here, not in feature 3,** because C29 reads its *Also in
  this commit* table. Feature 3 adds C30 and the joint sign-off.

## Known issues

<!-- What is known to be wrong now, and whether it blocks acceptance. -->

## Edit log

- **2026-10-26** — feature 1 built test-first: precheck rules, `builds_at`, `pipeline version`,
  version template
- **2026-10-26** — feedback triaged: M7, M8 widened to lone go-lives; date scheme for deploys
- **2026-10-26** — feature 1 accepted; M7, M8 re-agreed; lone-build stray table goes in 5-publish.md
- **2026-10-26** — feature 2 built test-first: C27, guess, gate, sole sign-off refused, status readiness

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
