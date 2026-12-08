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
`on`, write to the design patterns and the code standards, build the audit groups the design
agreed, and mark each `fixed` in its report in `docs/audits/` as it lands.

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

You drive: build it, start it, run every command, read every result. Tell the developer the
exact moment you need them and what to do ("submit the form twice and tell me what the banner
says"); never hand them a script to run and paste back. Record each requirement in the
acceptance table with how it was shown and a real verdict, `Pass`, `Pass with a limit` or
`Failed`, never "should pass". A check that could not be exercised is recorded as that; the
developer decides whether it is acceptable.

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
