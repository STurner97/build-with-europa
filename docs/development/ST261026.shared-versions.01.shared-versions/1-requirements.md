# Build ST261026.shared-versions.01 — Phase 1: Requirements

<!-- pipeline:nav -->
> **Build ST261026.shared-versions.01 — Builds that go live together** · Phase 1 of 5 · signed off
> [State](0-build.md) · [Design →](2-design.md) · [All builds](../README.md)
<!-- /pipeline:nav -->

## The problem

Pipeline assumes **one build, one go-live**. In a project that deploys, each build records
`version: none`, writes its own go-live checklist, runs its own live check, and is signed off and
tagged on its own. A developer whose builds need to go live **together** (because one depends on
another, because the live deploy is a manual job done in one sitting, or because users should
see related changes at once) has no way to say so:

- **Grouping is positional.** `VERSIONS.md` groups a build with no version of its own into the
  next build that has one (`_versions_table` in `cmd_index.py`). Nothing lets the developer name
  which builds go out together.
- **A version cannot be shared.** `check` (C21) refuses a version that is already tagged, so the
  second build to publish into the same version is refused.
- **The only workaround defeats the safeguards.** Publish's "nothing to deliver yet" completes
  and tags a build before it is live. The build tag then marks a commit that never went live,
  and the live check that review owed to publish (C25) quietly drops.
- **A build that is not ready can go live unannounced.** When a second build's branch reaches
  `main` before the first build goes live, the commit put live contains both. Nothing in
  pipeline notices, and the first build's record of what went live is then wrong.

The trigger was concrete: a build was waiting in publish for a manual go-live while the
developer wanted to start the next build, with no way to hold several finished builds and put
them live as one.

### Why this build, and why now

The developer's projects deploy by hand, and builds are now arriving faster than go-lives. Until
pipeline can hold finished builds and put them live together, the developer either publishes
every build separately or works around the publish gate, and loses the live-check guarantee.

## Scope

### Must have

| # | Requirement | Accepted by | Agreed |
|---|---|---|---|
| M1 | Several builds can record the same `version:`. `check` refuses a version only once it has gone live (is tagged), not while its member builds are still being built | Two builds in a test repo share a version; `check` passes on both until the version is tagged, then refuses a third build that names it | 2026-10-26 |
| M2 | A project that deploys can name its versions with the scheme in its `VERSIONS.md` (for example a date), and a version there means "the builds that go live together" | A deploy-project test build records a dated version and passes `check`; `reference/versioning.md` describes the deploy meaning | 2026-10-26 |
| M3 | A build whose review is signed off can wait, merged or not, in publish for its version, with a distinct status. `status`, `next`, `candidates` and the hook show it as unfinished and waiting, never as finished (amended 2026-10-26) | `pipeline status` in a test repo shows a waiting build distinctly; the hook does not block on it; the build has no tags | 2026-10-26 |
| M4 | Publish runs once per version: one go-live checklist combining every member build's configuration steps, data steps and rollbacks in order, and one go-live by the developer | The developer reads the combined checklist for a two-build test version and confirms both builds' steps and rollbacks are there, in order | 2026-10-26 |
| M5 | The live check has a row for every requirement each member build owes to publish, each with a real result. C25 still holds for every member build | `check` refuses the version's sign-off while any member's owed requirement has no row or no result | 2026-10-26 |
| M6 | One sign-off completes every member build of the version and tags each `build/<id>.<slug>` and `v<version>` on the commit that went live | After the sign-off in a test repo, every member's state file shows all five phases signed off, and every tag points at the go-live commit | 2026-10-26 |
| M7 | `check` refuses a go-live, of a version or of a build going live alone, while any build going live has not passed review or is not merged to `main` (amended 2026-10-26) | A test version with one member still in development, or unmerged, is refused with a message naming that build; so is a `version: none` build publishing unmerged | 2026-10-26 |
| M8 | Before every go-live, of a version or of a build going live alone, `check` names every open build that is not going live with it but whose code is already in the commit going live, and the sign-off refuses until each is acknowledged (amended 2026-10-26) | A test repo where another build's branch is merged to `main` gets a message naming that build before go-live, both for a shared version and for a `version: none` build publishing alone | 2026-10-26 |
| M9 | Single-build publish keeps working unchanged, for `version: none` and for a version with one member. Builds that validated before this build still validate and publish as before | The existing test suite passes unchanged, and `pipeline check` on an existing project with builds in flight reports nothing new | 2026-10-26 |
| M10 | Every Must is covered by tests in `pipeline/scripts/tests/test_pipeline.py`, and the skills, references and templates that describe publish and versions are updated to match | The test suite passes; the developer reads the updated `pipeline`, `pipeline-publish`, state-file, dispatcher and versioning documents and the publish template, and finds them true to the behaviour | 2026-10-26 |
| M11 | `pipeline version <v>` lists a version's members and their readiness, creates the version's document, and runs the go-live precheck (amended 2026-10-26) | The command lists a test version's members and states, creates its document, and reports the precheck's findings | 2026-10-26 |

### Should have

| # | Requirement | Accepted by | Agreed |
|---|---|---|---|
| S1 | `VERSIONS.md` lists each version's member builds by their shared `version:` value, with each member's state (planned, waiting, live), replacing the positional grouping | `pipeline index` in a test repo with two versions lists each version's members and states correctly | 2026-10-26 |
| S2 | `pipeline status` shows a version's readiness: which members are waiting, and which are still in earlier phases | The developer reads `pipeline status` for a part-ready test version and can tell what is holding it | 2026-10-26 |
| S3 | A build that slips can leave its version by changing its `version:`, and the remaining members go live without it | In a test repo, one member moves to a later version and the first version publishes without it | 2026-10-26 |
| S4 | The same mechanism serves projects that distribute, so several builds can go out in one alpha or beta | A distribute-project test version with two members publishes and tags both | 2026-10-26 |
| S5 | `pipeline format` adds the *Also in this commit* section to a build already in publish in a project that deploys, so it goes live under the new checks (added 2026-10-26) | `pipeline format` on a deploy-project test build in publish adds the section; a finished build and a distributing build are left alone | 2026-10-26 |
| S6 | `pipeline version <old> --rename <new>` renames a version before it goes live: every member's `version:`, the version document and the links to it, so a version can carry a working name until its go-live date is known. In a project that deploys, the sign-off refuses a version not named by a date unless the developer passes `--keep-name` (amended 2026-10-26) | In a test repo a two-member version is renamed: both members, the document and a member's link follow; a name already in use or tagged is refused; signing off under a working name is refused with the rename command | 2026-10-26 |

### Could have

| # | Requirement | Accepted by | Agreed |
|---|---|---|---|
| C1 | Moved to Must as M11 (amended 2026-10-26) | Accepted as M11 | 2026-10-26 |

### Won't have — in this build

| # | Deferred | Where it goes |
|---|---|---|
| W1 | Automating the go-live itself; it stays the project's own publish step, often `manual:` | Dropped: going live is the developer's act |
| W2 | Rolling back one build out of a version that has gone live; rollback stays per version | A later build, if it is ever needed |
| W3 | Merging build branches for the developer | Dropped: the team's own process |
| W4 | Regrouping finished builds into versions after the fact | Dropped |
| W5 | Running the check for non-member builds (M8) in CI | A later build |
| W6 | Moved to Should as S5 (amended 2026-10-26) | Built in this build |

## Decisions taken in this phase

- **The grouping is called a version, for both delivery types.** "Release" stays reserved: it
  means putting a version in front of the public, which is the developer's act and outside the
  workflow.
- **A joint go-live still proves every member build.** The live check keeps a row for each
  member's owed requirements (M5), so one build's failure cannot hide behind another's success.
- **This build is developed in a git worktree on its own branch.** The skills checkout every
  session loads stays on `main` until the developer publishes (see the brief's ground rules).

## Research for the design phase

| # | Question | What it settles |
|---|---|---|
| R1 | How to tell reliably that a build's code is in a given commit: the branch named in the build id, the `accepted:` commit's ancestry, or both, given that squash and rebase merges break ancestry (the brief's `merge` fact) | How M7 and M8 detect merged and stray builds, and what they cannot see |
| R2 | Whether Claude Code ignores a `docs/` folder with no `SKILL.md` inside `~/.claude/skills` | Whether this repo's build documents can live on `main` once published, or must move |
| R3 | Whether waiting builds should count when `layout.current_build` guesses the build, and in the hook's gate (`cmd_check.gate`) | M3's behaviour, and whether a waiting build makes every other command ask "which build?" |
| R4 | Whether the new rules need template format 3, and how `pipeline format --upgrade` moves a build across | How M9 is guaranteed for builds already in flight |
| R5 | Which document holds a version's go-live checklist, live check and rollback: a new version document, or one member's `5-publish.md` | Where M4–M6's record lives, and what `check` reads for C25 across members |
| R6 | What a waiting build's status is called, and whether it is a new `status:` value or a new state on the version | M3's vocabulary, and the state-file reference |

## Edit log

- **2026-10-26** — first draft: M1–M10, S1–S4, C1, W1–W6, R1–R6 proposed from the agreed plan.
- **2026-10-26** — developer agreed all rows as drafted via sign-off; M8, S1 kept at their priority.
- **2026-10-26** — C1 moved to Must as M11, from design push-back: precheck and version
  document need the command. C1 was "A `pipeline version <v>` command lists a version's members
  and their readiness". Developer agreed.
- **2026-10-26** — M7, M8 widened to every go-live, not only shared versions, from development
  feedback: a build going live alone has the same blind spot. M7 was "`check` refuses a
  version's go-live while any member build has not passed review or is not merged to `main`".
  M8 was "Before go-live, `check` names every open build that is not in the version but whose
  code is already in the commit going live". Developer agreed the change.
- **2026-10-26** — developer re-agreed M7, M8 wording.
- **2026-10-26** — W6 moved to Should as S5, from development feedback: builds already in
  publish move onto the new go-live checks through `pipeline format`. W6 was "Moving builds
  already waiting in publish onto the new flow", destination "Dropped: they publish alone, as
  today".
- **2026-10-26** — developer agreed S5 as a Should.
- **2026-10-26** — M3 no longer requires the branch merged before waiting, from testing on
  Jupiter: builds on one branch merge to `main` together, and M7's precheck checks the merge at
  go-live. M3 was "A build whose review is signed off and whose branch is merged can wait in
  publish for its version". Developer agreed the change; wording to re-agree.
- **2026-10-26** — S6 added, from testing on Jupiter: a go-live date is too flexible to name a
  version in advance, so a version carries a working name and is renamed to the date at go-live.
- **2026-10-26** — developer re-agreed M3 and agreed S6.
- **2026-10-26** — S6 gains the date guard, from development feedback: a forgotten rename would
  tag the working name and use it up. S6 was the same without its last sentence, accepted by the
  same test without the refused sign-off.
- **2026-10-26** — developer re-agreed S6 with the guard.
