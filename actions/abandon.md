# Abandon — stop a build or an iteration, keep its record

Abandon a build, or one iteration of a build, for good: mark it abandoned, keep every document as
the record of what was tried and why it stopped, and roll back the code it changed with git. For
when the developer says to scrap, abandon, cancel, drop or kill the work, or to start over
differently, at any phase before the build is complete. Not for a finished, tagged build (new
work undoes that), an iteration that passed review (a new iteration undoes that), nor for going
back a phase (`europa phase <name> --reopen`).

Abandoning is the developer's decision, never yours. Work that is going badly is put to them with
a recommendation; it is abandoned only when they say so.

What abandoning does:

- **Keeps the documentation.** The build's or iteration's folder stays, and so does every
  documentation change the work made elsewhere: anything under `docs/` and any Markdown file.
  They are the record of what was tried, what was learnt and why it stopped, and research often
  outlives the work that paid for it.
- **Rolls back the code.** Every other file changed since the work began goes back to how it was
  in the commit before: files added are removed, files changed or deleted are restored. The
  rollback is a **new commit on top of history**, never a reset or a rewrite, so nothing already
  pushed is disturbed and every removed line can be recovered.
- **Closes the work.** `status: abandoned`. An abandoned build: `phase` and `signoff` refuse it
  from then on, `check` and the gate hold it to bookkeeping only, it leaves `candidates`, and its
  iteration in progress is abandoned with it. An abandoned iteration: the build is free for the
  next one, and what the iteration took is met by nothing.

## Which

| The developer wants to stop | Command |
|---|---|
| The whole build | `europa abandon [build]` |
| Only the iteration in progress | `europa abandon [build] --iteration <name or number>` |

An abandoned iteration's `takes:` are now met by no iteration. Before the build can publish,
another iteration must take them, or the scope must be amended to move them to Won't-have (C27).
Tell the developer which requirements that is.

## The sequence

**1. Commit first.** `abandon` refuses a dirty tree, so uncommitted work is never mixed into the
rollback. Ask the developer to commit it — it stays recoverable in history — or to stash it.

**2. Show the plan before anything changes.**

```
~/.claude/skills/europa/scripts/europa abandon [build] [--iteration <name>] --dry-run
```

It names the commit the work began after — for a build, the one before its `0-build.md` was
added; for an iteration, the one before its `0-iteration.md` — and lists every file changed
since, as `keep` or `roll back`. Read the list; do not trust the rule blindly:

- **Work that is not this work's.** The rollback takes every code change since it began. A fix
  made along the way to something else, or other work interleaved with this, would be rolled
  back too. Spare a path with `--keep <path>` (repeatable; a folder keeps everything in it).
- **Shared files.** A file also changed by a teammate since the work began — in a commit merged
  in from another branch, or made by someone other than the build's owner — is listed as
  `shared` and kept, because rolling it back would undo their work. Put each one to the
  developer; if this work's part of it must still go, undo that part by hand, or roll it back
  whole with `--include-shared` only once the developer agrees.
- **Code that only looks like documentation**, such as a Markdown file a program reads, and
  documentation outside `docs/` that is not Markdown, such as install notes. Name each one to the
  developer and let them choose.
- **Generated or ignored files** never appear: only what git tracks is touched.

Put the list to the developer — what is kept, what is rolled back, anything ambiguous with your
recommendation — and **ask for an explicit yes**. This removes working code from the tree.

**3. Abandon.**

```
~/.claude/skills/europa/scripts/europa abandon [build] [--iteration <name>] [--keep <path>]...
```

It stages the rollback, sets `status: abandoned` and `next`, and records
`rolled_back: <before>..<last>`: the commit the code went back to and the last commit of the
work, from which anything can be recovered (`git checkout <last> -- <path>`). It commits nothing.

**4. Write the record.** The script never writes prose; you do, briefly:

- In the state file of what was abandoned, under *What changed during the build* (or *the
  iteration*), one dated line: abandoned, at which phase, the developer's reason in their terms,
  and where anything worth keeping now lives. For an iteration, a line in the build's state file
  too.
- In the current phase document's edit log, one dated line.
- Leave the requirement rows as they stand: an unagreed row in an abandoned build is the truth,
  and `check` no longer asks for agreement.

**5. Correct documentation that now describes code that is gone.** Kept documents outside the
work's folder may describe behaviour the rollback removed: a README section, a guide, a project
fact in `docs/project.md`, a recorded decision. Search for the names, commands and claims the
work introduced and fix each one, as review would. The work's own documents describe what was
tried and need no correcting.

**6. Check, then the developer commits, once.**

```
~/.claude/skills/europa/scripts/europa check
```

Then the developer commits the rollback, the state files and the record together, so the
abandonment is one commit anyone can read or revert. Run `europa suggest --all` for the file list
and give the developer the one commit, using the repo's message style with this as the subject's
words: `build <name> abandoned, code back to <short before>` (or `iteration <name> of build
<name> abandoned, …`). Do not run it.

**7. Tell the developer** what was rolled back, what was kept, the `rolled_back` range and how to
recover a file from it, and what comes next: for an iteration, the next iteration
(`europa iteration new <slug>`) and the requirements it must take; for a build, a new build
(`europa new <slug>`), which can link to this one's documents.

## What abandoning is not

- **Not going back a phase.** A defect found in review that needs coding again is
  `europa phase 3-code --reopen`. The work carries on.
- **Not undoing finished work.** A complete build is tagged, and may be live; `abandon` refuses
  it, and an iteration that passed review is refused too. Undoing either is new work.
- **Not deleting.** If the developer wants the work gone without a trace, that is a different
  request: say that abandoning keeps the record and ask which they mean.
