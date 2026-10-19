---
name: pipeline-git
description: Commit work during a pipeline build — small, frequent commits in the team's commit format (caveman by default), made by the agent without asking. Use whenever a pipeline build has a logical unit of work done (a passing test cycle, a fixed defect, an updated document, a recorded sign-off), before any sign-off that needs a clean tree, or when asked to commit, save progress, or tidy the git history of a build. Defines the caveman commit format, how a team's own convention replaces it, branch rules, resolving generated-index conflicts, what never gets committed, and what the agent must not do to history.
---

# pipeline-git — commits during a build

**Load the `pipeline` skill first if you have not.**

In a pipeline build **the agent commits**, without asking each time. The developer asked for it,
because more commits mean better version control: a smaller diff to review, a precise point to go
back to, and a history that shows how the build got where it is.

## When to commit

One logical change per commit, as soon as it is done:

- A development cycle step that is green — the failing test and the code that passes it together.
- A defect fixed, with its test.
- A document brought up to date, or a phase document filled in.
- Before any sign-off of `3-development`, `4-review` or `5-publish`, which refuse a dirty tree.
- **After** a sign-off: `pipeline signoff` rewrites the state file and the index, so commit them.

Never batch a day's work into one commit. If a commit message needs "and" between two unrelated
things, it is two commits.

## The team's format first

```
~/.claude/skills/pipeline/scripts/pipeline project commits
```

If the brief records a commit convention — a pattern such as `<Project> - <Area> - <what>`, or a
link to the team's guide — **write every commit in it**, and read the last few commits in
`git log` to match how the team actually uses it. Keep the rest of this skill: one logical change
per commit, and the build and requirement refs when the convention has room for them. Caveman,
below, is the format when the brief records none.

## Caveman format

Short words. Drop articles and filler. Fragments are fine. Say what changed and, when it is not
obvious, why — nothing else.

```
<scope>: <what changed>

<why, in fragments, only if not obvious>

<refs>
```

- **Subject** — at most 50 characters, lowercase, imperative, no full stop. `scope` is the area
  touched: a component, `docs`, `tests`, `build`, `pipeline`.
- **Body** — optional. One or two short lines. No "this commit", no "in order to", no restating
  the diff.
- **Refs** — build and requirement ids when they apply: `build ST261019.master.01 · M8 S3`.
- End with any attribution line the environment requires, after a blank line.

Good:

```
store: skip unreadable snapshot.json

one bad file broke whole listing. now skipped, counted in store read.

build ST261019.master.01 · S3 · review
```

```
docs: mark next steps 1 and 2 done
```

```
defaults: reset budget too
```

Not this:

```
Updated the SnapshotStore class so that it now handles the case where a snapshot.json file
cannot be parsed, in order to make the system more robust.
```

## Branches, and working beside a team

- **When the brief records a `main` branch, never commit to it directly.** Work on the build's
  branch; reaching `main` is the team's process — a pull request, a review, a merge — and the
  developer's act.
- **A conflict inside a generated region** — between `<!-- pipeline:… -->` fences in
  `docs/development/README.md`, `VERSIONS.md` or a phase document's navigation — is not a real
  conflict. Those regions are rebuilt from the state files: take either side, run
  `pipeline index`, and commit the result.
- **A conflict in a state file or a phase document is real.** Read both sides; a teammate's build
  is theirs, so ask before choosing for them.

## What never goes in

Check `git status` before every commit. **If the pending file count is far larger than the work,
something is not ignored** — build output, caches, bytecode, test output, or the user's own data
the build stores at run time. Ignore it in `.gitignore`; never commit it to make the tree clean.

Stage paths explicitly (`git add <paths>` or `git add -A <dir>`), not blindly, and read
`git diff --cached --stat` before committing.

## What the agent must not do

- **Push**, or touch any remote, unless the developer asks.
- **Rewrite history** that anyone else may have: no `--amend`, rebase or `--force` on anything
  pushed. Amending your own unpushed commit to fix its message is fine.
- **Tag.** Tags are the dispatcher's: `pipeline signoff` creates `build/<id>-<slug>` and `v<version>`.
- **Commit around a refusal.** If `signoff` refuses a dirty tree, commit the work, do not stash it.
