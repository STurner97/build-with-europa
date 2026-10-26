# Build ST261026.shared-versions.01 — Phase 4: Review

<!-- pipeline:nav -->
> **Build ST261026.shared-versions.01 — Builds that go live together** · Phase 4 of 5 · in progress
> [← Development](3-development.md) · [State](0-build.md) · Publish → · [All builds](../README.md)
<!-- /pipeline:nav -->

## Deployment

None. The project has no test environment: the brief records `deploy` as `—`, and a build
reaches its users only by publish, which merges it to `main` in `~/.claude/skills`. Final
acceptance ran the worktree's own dispatcher, in throwaway repositories and read-only against
Jupiter. Nothing was deployed, so there is nothing to roll back here; rolling back a published
build is publish's (revert the merge on `main`).

## Documents checked against reality

| Document | Matches | Corrected |
|---|---|---|
| [0-build.md](0-build.md) | Yes | Review line added to *What changed during the build* |
| [1-requirements.md](1-requirements.md) | Yes: every row's current text matches the build. M7 and M8 say "before every go-live", which was true of a lone build only after review's fix (issue 1) | — |
| [2-design.md](2-design.md) | No: it described the plan before development's scope changes | Rewritten to the build: waiting before merge (M3); the precheck always runs; the lone-build precheck in `check` and the sign-off; S5's `format`; S6's rename and C31; where `golive_commit` lives; R4's one exception; the feature plan as built; the Jupiter manual check |
| [3-development.md](3-development.md) | Mostly | A feedback row said `format` does not add the stray table, which S5 reversed; *How it works* gains the lone precheck in `check`, the small build, and drops a stale reference to the design |
| [research/](research/) | Yes | — |

## Requirements met

| # | Requirement | At development | Now | Owed to publish |
|---|---|---|---|---|
| M1 | Several builds share a version; refused only once tagged | Pass | Pass | — |
| M2 | A deploy project names versions by its scheme | Pass | Pass | — |
| M3 | A reviewed build waits in publish, merged or not, shown unfinished | Pass | Pass | The `Stop` hook stays silent on a waiting build in a live Claude Code session (MC1): SLT oversight in Jupiter, waiting in `teacher-dashboard` under the published skills |
| M4 | One combined go-live checklist per version | Pass | Pass | — |
| M5 | Every member's owed live check has a result before the version signs off | Pass | Pass | — |
| M6 | One sign-off completes every member and tags all at the go-live commit | Pass | Pass | — |
| M7 | Go-live refused while a build going live is unmerged or not reviewed | Pass | Pass: a lone build is now named by `check` before its go-live, not only at its sign-off (issue 1) | — |
| M8 | Every other open build in the go-live commit named until acknowledged | Pass | Pass: named by `check` before a lone go-live (issue 1); a small build can acknowledge (issue 2) | — |
| M9 | Single-build publish and existing builds unchanged | Pass | Pass with a limit: `check` now runs the go-live precheck for a deploy build in publish going live alone, the developer's choice for issue 1, so Jupiter's SLT oversight shows C28 (not in `master`) while it is in publish alone; nothing else changed, and the 161 original tests pass unmodified | No `docs` skill appears in a fresh session once `docs/` is on `main` in `~/.claude/skills` (MC2) |
| M10 | Every Must tested; skills, references and templates match | Pass | Pass: documents corrected in review, below | — |
| M11 | `pipeline version` lists members, creates the document, runs the precheck | Pass | Pass: `none` is refused as a version (issue 3) | — |
| S1 | `VERSIONS.md` by shared version value, with states | Pass | Pass | — |
| S2 | `status` shows what holds a version | Pass | Pass | — |
| S3 | A member that slips leaves its version | Pass | Pass | — |
| S4 | The same flow serves a project that distributes | Pass | Pass | — |
| S5 | `format` brings builds already in publish onto the go-live checks | Pass | Pass | — |
| S6 | Version rename, and C31 on a working name | Pass | Pass | — |
| C1 | Moved to Must as M11 | Pass | Pass, as M11 | — |

## Existing documentation brought up to date

| Document | What was out of date | Fixed |
|---|---|---|
| `pipeline-design/SKILL.md` | "A project that deploys usually has no version users see", the rule the design said this build retires | A deploy build has a version only when it goes live with others, named by the scheme |
| `pipeline/templates/2-design.md` | The same rule in the Version prompt | The same fix |
| `pipeline-signoff/SKILL.md` | *Completing a build* knew only the per-build sign-off | Builds in one version sign off together with `signoff --version`; a member alone is refused |
| `pipeline-publish/SKILL.md` | The precheck ran only at the sign-off; a small build had nowhere to acknowledge; two unwrapped lines | `pipeline check` runs the precheck before the checklist is handed over; a small build's table goes in its state file; rewrapped |
| `pipeline/SKILL.md` | The `version` row lacked `--rename`; the precheck paragraph did not say which command runs it; two unwrapped lines | Fixed |
| `pipeline/reference/dispatcher.md` | `check` did not mention the lone precheck; the sign-off read only `5-publish.md`; `none` was accepted as a version | The three behaviours described |
| `pipeline/reference/state-file.md` | The size gate was silent on a small build going live past other builds | One sentence on its *Also in this commit* section |
| `docs/project.md` | Checked: stack, test command, delivery and publish are unchanged | — |

No binding decision was recorded: the rules this build sets live in the skills themselves.

## Issues found in review

| Issue | Evidence | Size | Outcome |
|---|---|---|---|
| 1. A build going live alone was prechecked only in its sign-off, which comes after the go-live and the live check: a stray build was named only once it was live, against M8's "before every go-live" | `cmd_check.run` ran `validate` only; `pipeline version` serves shared versions only. First block in Evidence: `check` now names the stray | Small: a few lines in `check`, test first | Fixed after the accepted commit: `cmd_check._going_live_alone`, sharing `precheck_alone` and `golive_commit` (moved into `cmd_check`) with the sign-off; tests `test_check_names_a_stray_before_the_go_live`, `test_check_leaves_a_waiting_member_to_its_version`. Not verified live until publish |
| 2. A small build going live alone past another open build could never be signed off: C29 asked for a row in a `5-publish.md` a small build does not have | Scratch repo: `signoff` on a small build refused on C29 with no document to add the row to. First block in Evidence, scene 2: now acknowledged in its state file | Small | Fixed after the accepted commit: `precheck_alone` reads a small build's state file; test `test_a_small_build_acknowledges_in_its_state_file`. Not verified live until publish |
| 3. `pipeline version none` gathered every `version: none` build into one version and wrote `versions/none.md`; `--rename` then moved them all, a teammate's included | Scratch repo: `version none` created `versions/none.md`; `version none --rename 2026-11-09` moved two unrelated builds. First block in Evidence, scene 3: now refused | Small | Fixed after the accepted commit: `version`, `--rename` and `signoff --version` refuse `none`; test `test_none_is_not_a_version`. Not verified live until publish |

## Final acceptance

| # | Check | How | Result |
|---|---|---|---|
| FA1 | Issue 1: `check` names a stray before a lone go-live, and is clean once it is acknowledged | Scene 1 of the first Evidence block; the developer judges the message | |
| FA2 | Issue 2: a small build acknowledges a stray in its state file and signs off | Scene 2 of the first Evidence block | |
| FA3 | Issue 3: `none` refused by `version`, `--rename` and `signoff --version` | Scene 3 of the first Evidence block | |
| FA4 | M9's changed verdict: `pipeline check` in Jupiter from the new code, read-only | Evidence; the developer judges whether C28 on SLT oversight is the right thing to see | |
| FA5 | Smoke test of the main path: a two-build version with a working name is refused under it, renamed to its date, signed off together, every tag on one commit | Evidence: the S6 and joint sign-off scenes rerun on the reviewed commit | |
| FA6 | The full test suite | `pipeline project test` on the reviewed commit | |

MC1 (the hook in a live session) and MC2 (no `docs` skill) cannot run before publish: the
installed hook and the skill list both come from `~/.claude/skills`, which stays on `main` until
then. Both are owed to publish under M3 and M9 above.

## What this build retired

- **Positional grouping for named versions:** removed. `_versions_table` groups by version value;
  positional riding stays for `version: none` builds only, as designed.
- **The per-build completion block in `cmd_signoff.run`:** removed into `_complete`, which both
  sign-off paths call.
- **Advice to defer a go-live through "nothing to deliver yet":** removed. `pipeline-publish`
  sends a build waiting for others to *Going live with other builds*; "nothing to deliver yet"
  stays for a build that delivers nothing.
- **"A deployed service usually has no version":** removed from `pipeline/SKILL.md`,
  `pipeline-publish` and `reference/versioning.md` in development. It survived in
  `pipeline-design/SKILL.md` and `templates/2-design.md` until review removed it.

Nothing predicted is still there.

## Next steps

1. **Publish this build** (not a new build): merge to `main` in `~/.claude/skills` and push,
   then prove MC1 and MC2, rejoin SLT oversight to `teacher-dashboard` in Jupiter (steps in
   [0-build.md](0-build.md)), and rewrite the scheme in Jupiter's `VERSIONS.md`.
2. **A skills-version guard: recommended next build.** Development found that skills older than
   this build reject `awaiting-version` (C1), and their hook then blocks every turn in the
   project. Today the only defence is a sentence in the state-file reference. A project could
   record the skills it needs, so an older copy says "update your skills" instead of failing.
   It is first because it is the riskiest unknown: a teammate with stale skills is stopped
   without being told why.
3. **W5: the stray-build check in CI**, once a project's CI can run the dispatcher. `check` now
   runs the lone precheck, so CI would need only to call it.
4. **W2: rolling back one build out of a version that has gone live**, only if a real rollback
   ever needs it.

## Edit log

- **2026-10-26** — review: documents checked; design rewritten to the build; three issues found
  and fixed test-first (lone precheck in `check`, small build, `none`); skills and references
  brought up to date; next steps written.

## Evidence
