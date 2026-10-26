---
build: ST261026.shared-versions.01.shared-versions
phase: 4-review
status: in-progress
size: standard
owner: Scott Turner
format: 2
signed_off: 1-requirements, 2-design, 3-development
signed_off_by: 1-requirements=Scott Turner, 2-design=Scott Turner, 3-development=Scott Turner
blocked_on: 
accepted: f6e45f667c403ac39a82c2fb4be8d776cc5f1fd2
version: none
gate: documents match reality, final acceptance passed, next steps written
next: developer commits review fixes; then final acceptance FA1-FA6 on that commit
updated: 2026-10-26
---

# Build ST261026.shared-versions.01 — Builds that go live together

**Read this file first.** It is the only file you need to know where this build stands.

## What this build is

Lets several finished builds go live together as one version: builds share a `version:`, wait
in publish until the version is ready, and are put live, live-checked, signed off and tagged
together, with `check` refusing a version whose members are not ready and naming any build that
would go live without being in it.

## Why it is this build

Builds are arriving faster than manual go-lives, and today every build must go live on its own
or work around the publish gate. See [1-requirements.md](1-requirements.md).

## What changed during the build

- **2026-10-26** — first build in this repository: brief written, development in a git worktree
  on branch `shared-versions` (brief's ground rules).
- **2026-10-26** — scope moved in development: M7, M8 cover a build going live alone; M3 lets a
  build wait before merge; S5 (W6 moved) and S6 (rename, C31) added. See the edit log of
  [1-requirements.md](1-requirements.md) and the triage in [3-development.md](3-development.md).
- **2026-10-26** — tested on Jupiter; SLT oversight's waiting state undone until publish, because
  the installed skills reject the new status (notes below).
- **2026-10-26** — review found and fixed three issues, a lone build's precheck now in `check`
  among them; M9 is a pass with a limit. See [4-review.md](4-review.md).

## Open questions

| # | Question | Status |
|---|---|---|

## Notes for whoever picks this up

- Work in the worktree, never in `~/.claude/skills`: that checkout is live for every session.
- Test the dispatcher from the worktree's own `pipeline/scripts/`; the `pipeline` script under
  `~/.claude/skills` is the live copy on `main`.
- **After publish, in Jupiter:** SLT oversight joins version `teacher-dashboard` (developer's
  decision, 2026-10-26; undone until then because the old hook rejects the status). Set its
  `version: teacher-dashboard` and `status: awaiting-version`; add a dated line to its state
  file; point its `5-publish.md` Version table at `../versions/teacher-dashboard.md`; run
  `pipeline version teacher-dashboard`. Rewrite the scheme in Jupiter's `VERSIONS.md` to the
  deploy scheme in `reference/versioning.md`.
