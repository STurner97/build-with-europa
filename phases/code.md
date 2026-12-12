# Phase 3: Code

Code the design until the developer accepts the iteration, moving at will between three steps:
**write** (the tests, then the code), **verify** (run the tests, fix what fails) and **accept**
(the developer checks the working output). There is no sign-off between steps, only one at the
end, on **the accepted commit**. Unit tests prove the code does what you meant; only the
developer running it proves it does what they meant. Model: **sonnet**.

A fresh session reads the build's and the iteration's state files, the design's feature plan and
the parts the next feature touches, and `3-code.md` if coding has begun. The state file's
`step:` (`write`, `verify` or `accept`) says where the work was; `europa phase 3-code` sets
`write`, and you edit it when the step changes. It is a note, not a gate.

In an **old flat build** the phase covers every Must in `1-requirements.md`; one from before the
rename calls it `3-development`, with a `3-development.md`: keep that name.

## Before the first feature

**The stack.** `europa project stack`: if recorded, it is binding. Otherwise agree it with the
developer, install a boilerplate with its test tooling, and record both in `3-code.md` and
`docs/project.md`. Never scaffold over an existing stack; if it has no test tooling, add only
that. From now on the brief needs a working `test` command (C16).

**The feature plan** comes from the design. If it was planned in layers, raise it before
building: a plan that reaches the real system last gives the developer nothing to accept until
everything exists.

## Write

Take the next feature, or the change feedback asked for. Write the failing tests first, then the
code to the design. Honour the design's seams: the adapter stays thin and gets a manual check.
Where the code must depart from the design, record where and why in **How it works**; a
departure from what the developer approved is a question for them. When `standards:` is
`on`, write to the design patterns and the code standards, and build the groups the design's
*Code standards* section agreed like the rest of the design.

**Comments only when absolutely necessary**: when the code cannot say it, such as a reason that
is not visible, a workaround, or a constraint from outside. Make the code say it first, with a
better name or a smaller method. Never what the code does, never the history of a change, never
code commented out. When one is needed: single-line and terse. **Logging** is for debugging and
errors only, never narration of normal operation. Where the design says user-facing text is in
Simplified Technical English, write it with the `/asd-ste100` skill.

## Verify

Run the project's test command, never one you invent: `europa project test`. When a test fails,
decide which is wrong before touching either: a wrong expectation is fixed in the test (and
`3-code.md` says so), a wrong behaviour in the code. A failure that shows the design or plan is
wrong goes back to write, or to the developer if it changes what they approved. When the tests
pass, give the developer the commits: [git.md](../actions/git.md).

## Accept

**Protect the developer's data.** Acceptance runs on a real system, the developer's own or a
shared test environment. A step that deletes or overwrites (a limit that evicts, a restore that
replaces, a cleanup) runs on throwaway data made for the test, or after a backup you have taken
and named; say which before running it. Other people's data is never throwaway.

You drive: build it, start it where you can, run every command, read every result, and prepare
everything the checks need: folders, test files and throwaway data, each at a path you name. The
developer does only what needs a person: a click, a choice in a dialog, a look at a screen. A
list of commands to run and paste back is not a check; you run them and read the output. Record
each requirement in the acceptance table with how it was shown and a real verdict, `Pass`,
`Pass with a limit` or `Failed`, never "should pass". A check that could not be exercised is
recorded as that; the developer decides whether it is acceptable.

**Write each developer check as a walkthrough.** A lite build follows its own rules below. In
a full build, every manual check the developer must do gets a heading `### Check <n>: <what it
proves>` in `3-code.md`, below the *Manual checks* table. The table row stays one line and
points to it. The walkthrough has:

- **Setup**: what you have already done, with the full path of every folder and file. Where
  only the developer can start the app, because you cannot see or drive its window, give the
  command in full, with the folder to run it in and what shows when it is up.
- **Steps**: numbered, one action each. Say where it happens (the window, the menu, the field),
  give the exact value to type or choose, and write what to expect straight after it, with the
  exact text of any message and the default of any dialog. Never "pick a suitable folder", "edit a
  rule" or "do the same for": give the path, the name, the value. Order the steps so that an
  earlier one cannot spoil a later one, such as a second window or a file already written.
- **Report**: what to tell you. It is "passes", or the step number and what they saw instead.
- **Cleanup**, when the check leaves files or data behind: the paths, and who removes them.

Give the same walkthrough in your reply, in the order it is done, not a summary of the
document. Write it for someone who has not read the design. Do every step you can yourself first,
and mark an expectation you could not verify as not run by you. When the developer asks what a
step means, the step was too vague: rewrite it in the document, not only in the reply.

**Triage every piece of feedback** into the feedback table, one of three ways, with your
recommendation; the developer chooses:

- **Do it now**: a defect, or a change inside what the iteration takes. Back to write, test first.
- **Defer it**: into the scope's Won't-have with a destination. Never built because it was small
  and you were in the file.
- **Change a requirement**: an amendment to `1-scope.md` ([scope](scope.md#amendments)); add it
  to `takes:` if this iteration delivers it.

An answer not available yet is an `O<n>`; carry on with what does not depend on it.

## Lite builds

The phase covers the whole build, its state is `0-build.md`, and its plan is the design's
**Checks**. The **Acceptance** table starts as those rows, with their ratings, and gains a
*Result* ([../reference/lite.md](../reference/lite.md#results)):

- **Agent rows are yours.** Prove each with `europa evidence` and write a result that cites it.
  Do not ask the developer to look at these.
- **Developer rows are theirs.** Drive everything you can; tell them what to do and what to look
  for; record what they saw.
- **An agent row you cannot prove** reads `Not checked: risk accepted (score n)`.

A check code shows is needed gets a new row, rated the same way. If a rating proves wrong (the
logic was harder, the change reaches data), re-rate it and say so in the edit log. Deferring
goes to someone else's system or Dropped. Aim for under 150 lines, evidence not counted.

## Keep `3-code.md` true

It describes the iteration as it is now. **How it works** is for someone changing this code in
six months: its shape, the subtle parts, what looks wrong but is deliberate, where to start
reading.

## The gate

Every Must taken has a real verdict (C17; in a lite build every row a result its rating allows,
C31), the tests pass, manual checks are recorded, and the developer has committed. Show the test
run and the acceptance table, name the decisions they might disagree with and anything not
exercised, then [sign-off](../actions/signoff.md). It records the commit as `accepted:` and
refuses a dirty tree, because code nobody can check out again was not really accepted.
