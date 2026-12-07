---
name: europa-abandon
description: Abandon a europa build for good — mark it abandoned, keep every document as the record of what was tried and why it stopped, and roll back the code it changed with git. Use when the developer says to scrap, abandon, cancel, drop or kill a build, or to start over with a different build, at any phase before the build is complete. Not for a finished, tagged build (a new build undoes that), nor for going back a phase (europa phase --reopen).
---

# Abandon — stop a build, keep its record

**Load the `europa` skill first if you have not.**

Abandoning is the developer's decision, never yours. A build that is going badly is put to them
with a recommendation; it is abandoned only when they say so.

What abandoning does:

- **Keeps the documentation.** The build's folder stays, and so does every documentation change
  the build made elsewhere: anything under `docs/` and any Markdown file. They are the record of
  what was tried, what was learnt and why it stopped, and research often outlives the build that
  paid for it.
- **Rolls back the code.** Every other file the build changed goes back to how it was in the
  commit before the build began: files it added are removed, files it changed or deleted are
  restored. The rollback is a **new commit on top of history**, never a reset or a rewrite, so
  nothing already pushed is disturbed and every removed line can be recovered.
- **Closes the build.** `status: abandoned`. `phase` and `signoff` refuse it from then on;
  `check` and the gate hold it to bookkeeping only, since it will never be complete; it leaves
  the next build's `candidates`.

## The sequence

**1. Commit first.** `abandon` refuses a dirty tree, so uncommitted work is never mixed into the
rollback. Ask the developer to commit it — it stays recoverable in history — or to stash it.

**2. Show the plan before anything changes.**

```
~/.claude/skills/europa/scripts/europa abandon [build] --dry-run
```

It names the commit the build began after and lists every file changed since, as `keep` or
`roll back`. Read the list; do not trust the rule blindly:

- **Work that is not this build's.** The rollback takes every code change since the build
  began. A fix made along the way to something else, or another build's work interleaved with
  this one, would be rolled back too. Spare a path with `--keep <path>` (repeatable; a folder
  keeps everything in it).
- **Shared files.** A file also changed by a teammate since the build began — in a commit merged
  in from another branch, or made by someone other than the build's owner — is listed as
  `shared` and kept, because rolling it back would undo their work. Put each one to the
  developer; if this build's part of it must still go, undo that part by hand, or roll it back
  whole with `--include-shared` only once the developer agrees.
- **Code that only looks like documentation**, such as a Markdown file a program reads, and
  documentation outside `docs/` that is not Markdown, such as install notes. Name each one to the
  developer and let them choose.
- **Generated or ignored files** never appear: only what git tracks is touched.

Put the list to the developer — what is kept, what is rolled back, anything ambiguous with your
recommendation — and **ask for an explicit yes**. This removes working code from the tree.

**3. Abandon.**

```
~/.claude/skills/europa/scripts/europa abandon [build] [--keep <path>]...
```

It stages the rollback, sets `status: abandoned` and `next`, and records
`rolled_back: <before>..<last>`: the commit the code went back to and the last commit of the
build, from which anything can be recovered (`git checkout <last> -- <path>`). It commits nothing.

**4. Write the record.** The script never writes prose; you do, briefly:

- In the state file, under *What changed during the build*, one dated line: abandoned, at which
  phase, the developer's reason in their terms, and where anything worth keeping now lives.
- In the current phase document's edit log, one dated line.
- Leave the requirement rows as they stand: an unagreed row in an abandoned build is the truth,
  and `check` no longer asks for agreement.

**5. Correct documentation that now describes code that is gone.** Kept documents outside the
build folder may describe behaviour the rollback removed: a README section, a guide, a project
fact in `docs/project.md`, a recorded decision. Search for the names, commands and claims the
build introduced and fix each one, as review would. The build's own documents describe what was
tried and need no correcting.

**6. Check, then the developer commits, once.**

```
~/.claude/skills/europa/scripts/europa check
```

Then the developer commits the rollback, the state file and the record together, so the
abandonment is one commit anyone can read or revert. Run `europa suggest --all` for the file list
and give the developer the one commit, using the repo's message style with this as the subject's
words: `build <id> abandoned, code back to <short before>`. Do not run it.

**7. Tell the developer** what was rolled back, what was kept, the `rolled_back` range and how
to recover a file from it, and that the next build is started with `europa new` (which allocates
a new id; an abandoned build keeps its own). If they want to restart the same idea
differently, that is a new build, which can link to this one's documents.

## One iteration

In a build made of iterations, `abandon --iteration <name>` (or its number) stops just the
iteration in progress: the same sequence, with the rollback counted from when the iteration began.
The build carries on, free for the next iteration. Whatever the iteration took is now met by
nothing: tell the developer that another iteration must take it, or the scope be amended to move
it to Won't-have, before publish. Write why under the iteration's *What changed during the
iteration*. An iteration that passed review is not abandoned: undo it with a new iteration.

## What abandoning is not

- **Not going back a phase.** A defect found in review that needs coding again is
  `europa phase 3-code --reopen`. The build carries on.
- **Not undoing a finished build.** A complete build is tagged, and may be published; `abandon`
  refuses it. Undoing it is new work — a build of its own, with its own requirements.
- **Not deleting.** If the developer wants the build gone without a trace, that is a different
  request: say that abandoning keeps the record and ask which they mean.
