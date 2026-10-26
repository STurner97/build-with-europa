---
name: pipeline-publish
description: Prepare a version to go live and get it approved — once every build in it is reviewed and the developer decides the version is complete. Writes one go-live checklist, release notes, live checks and rollback for the whole version, runs the go-live precheck, and records the developer's approval at a commit. Use when the developer says publish, ship, go live, deploy, release or approve a version, or when a version's step is publish. The merge and the go-live are the developer's, by hand; pipeline-live follows.
model: sonnet
---

# Publish — approve the version for go-live

**Load the `pipeline` skill first if you have not.** Whether the version is complete is the
**developer's** decision: never publish because the builds ran out.

```
~/.claude/skills/pipeline/scripts/pipeline phase publish
```

It refuses while any build is unreviewed. Read `version.md`, each build's `4-review.md` (its
*Requirements met*, *Next steps*, known issues) and the brief's `publish` fact. Nothing more.

## 1. Close the scope

Every row of the version's *Scope* is done, moved to a later version, or dropped. A row still
`planned` is the developer's decision: another build, or move it. `check` refuses an open row.

## 2. Write how it goes live

In `version.md`, for the whole version, drawn from every build:

- **Go-live checklist.** One ordered list: the commit to merge (it is the approved commit, so say
  "the approval commit"), which applications to publish, configuration, data steps in dependency
  order, and the way back for each. Each step names the build it comes from. Use the project's
  own publish step (`pipeline project publish`); a `manual:` step is the developer's, and you
  never do it.
- **Release notes**, for the people who use it: what they can now do, what changed, what is
  known not to work.
- **Live checks.** One row per requirement a build owes to go-live, named `<NN>/<id>` (e.g.
  `01/M3`), plus a smoke check of the main path. Result `waits for go-live`. `check` refuses a
  missing row (C25).
- **Rolling back**, for the whole version.
- A dated edit-log line.

## 3. The precheck

`pipeline check <version>` reads the commit that would go live (HEAD, once committed) and
reports:

- **C28** — a build not reviewed, or its review not committed.
- **C29** — an unfinished build from another version is in that commit (merged in from somewhere).
  The developer takes it out, or acknowledges it under *Also in this commit* with why it can go
  live; you may draft the reason with Agreed `proposed`; only their yes makes it a date.
- **C32** — an earlier version on this branch is approved but not live: it goes live first.

## 4. The approval

Run `pipeline suggest`, give the developer the commits, wait until they have committed. Set
`status: awaiting-signoff`, run `pipeline check <version>`, and put the gate to them as
`pipeline-signoff` describes: banner verbatim, then the checklist, the release notes and the live
checks, linked. On their yes:

```
~/.claude/skills/pipeline/scripts/pipeline signoff <version>
```

It records `approved: <commit>`. Then, by hand, the developer commits the approval record, merges
**that commit** into the main branch (`pipeline version show` prints the command) and goes live
following the checklist. Next: `/pipeline-live` on Haiku, once it is live.
