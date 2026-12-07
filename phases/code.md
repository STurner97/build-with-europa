# Phase 3 — Code

Code the iteration's design in three steps you move between at will, until the developer accepts
the iteration: **write** (the tests, then the code to the design), **verify** (run the tests and
fix what fails) and **accept** (the developer checks the working output and gives feedback).
Every piece of feedback is triaged: do now, defer with a destination, or change a requirement.
Model: **sonnet**.

The iteration's design must be signed off. In an **old flat build** the phase covers the whole
build, every Must in `1-requirements.md`, and builds from before the rename call it
`3-development` with a `3-development.md`: they keep the name; never rename their documents.

In a **lite build** the phase covers the whole build, its state is in `0-build.md`, and its plan
is the design's **Checks** table instead of a feature plan. Write, verify and accept work as
below, with one difference in accept: who checks each row is decided by its rating (see *Accept
in a lite build*). Aim for `3-code.md` under 150 lines, evidence not counted.

| Step | What happens | Who |
|---|---|---|
| **write** | Write the tests the code must pass, then the code to the design | The agent |
| **verify** | Run the tests and fix any issues | The agent |
| **accept** | The developer checks the working output and gives feedback | The developer judges; the agent drives |

The steps are not a sequence and have no sign-off between them. Move to any step at any time:
feedback in accept sends you back to write, a fix in verify can show that a test was wrong, and a
feature that passes verify goes to accept. Unit tests prove the code does what you meant; only the
developer running the thing proves it does what they meant, and the second kind of finding keeps
changing the first. The phase has one sign-off, at the end, on **the accepted commit**: the code
the developer has accepted, requirement by requirement. (Releasing is out of scope here.)

**Record the step.** The iteration state file's `step:` line says which step the work is in:
`write`, `verify` or `accept`. `europa phase 3-code` sets it to `write`. When you move to another
step, edit the line. It is a note for a resumed session, not a gate: nothing checks it, and the
developer can move the work to any step by saying so.

A fresh session reads the build's and the iteration's state files (`step:` included), the
iteration's `2-design.md` feature plan and the parts of it the next feature touches, and its
`3-code.md` if coding has begun.

## Who does what

| | The developer | The agent (you) |
|---|---|---|
| Decides | Scope, priorities, design choices, what counts as accepted | Nothing that is theirs to decide |
| Does | Only what needs a person: an action in the running app, a look at a screen, a judgement | Everything else: tests, code, builds, running every command, recording results |
| Is asked | Choices with a recommendation, and what they saw | — |

Never hand the developer a script to run and paste back. Run it yourself and tell them the exact
moment you need them: "submit the order form twice and tell me what the banner says", or
"press Next four times and tell me which screen you're on".

## Before the first feature

**The stack.** Read `europa project stack`. If the brief records it, that is the answer and it is
binding; say so in one line and move on. Ask "new stack or existing?" only when the brief does not
know. On a new stack, agree it with the developer, install a boilerplate with its test tooling,
and record both in the phase document and `docs/project.md`. On an existing stack, never
scaffold over it; if it has no test tooling, stand up test tooling only.

`docs/project.md` must record a working `test` command from now on — `check` fails without it
(C16).

**The feature plan.** Take it from the iteration's `2-design.md`. A feature is a thin path through
the whole system that the developer can run and judge, including the real external system. If the
design planned in layers instead, raise it before building: a plan that reaches the real system
last gives the developer nothing to accept until everything exists, and the integration bugs
arrive all at once.

## Write — the tests, then the code

Take the next feature from the plan, or the change that feedback asked for. First write the
failing tests it must pass, then the code to the design. Where code touches a system you do not
control, honour the design's seam: the adapter stays thin and gets a manual check instead.

Code to the design. Where the code has to depart from it, say so, and record where and why in the
phase document's **How it works**. A departure that changes what the developer approved is a
question for them, not a decision for you.

## Verify — run the tests and fix any issues

Run the project's own test command, never one you invent:

```
~/.claude/skills/europa/scripts/europa project test
```

When a test fails, decide which is wrong before touching either. A wrong expectation is fixed in
the test, and the phase document says so; a wrong behaviour is fixed in the code. Fix and run
again until the tests pass. A failure that shows the design or the feature plan is wrong goes back
to write, or to the developer if it changes what they approved.

A claim about a system you do not control, made while coding, needs its evidence like any other:
[../reference/research.md](../reference/research.md).

## Accept — the developer checks the working output

**Protect the developer's data.** Acceptance runs on a real system — the developer's own, or a
test environment teammates share — so a command that deletes or overwrites — a limit that
evicts, a restore that replaces, a cleanup — runs on throwaway data made for the test, or after
a backup you have taken and named. Say which before you run it. On a shared environment, other
people's data is never throwaway. A test that destroys the data it was meant to protect has cost
more than the bug.

Run the feature for real. You drive: build it, start it, issue every command, read every result.
The developer does the human parts, checks the output and tells you what they see. Record each
requirement the feature covers in the acceptance table with how it was demonstrated and a real
verdict — `Pass`, `Pass with a limit`, `Failed` — never "should pass". Record manual checks the
same way. A check that could not be exercised is recorded as exactly that; the developer decides
whether it is acceptable.

**Triage every piece of feedback.** Into the feedback table, one of three ways:

- **Do it now** — a defect, or a change inside what the iteration takes. Back to write: test
  first, then the fix.
- **Defer it** — a new idea. It goes into the scope's Won't-have list with a destination: a later
  iteration of this build (it comes back by amendment), someone else's system, or Dropped —
  never a later build. It is not built because it was small and you were already in the file.
- **Change a requirement** — the agreed scope was wrong. Amend the row in `1-scope.md` in place,
  set its Agreed cell back to `proposed`, put the old wording and why in the edit log, and ask the
  developer to re-agree it; `check` refuses the next sign-off until they do. A new Must, a
  narrowed Must or a promoted Could all go this way. If the iteration is to deliver it, add it to
  `takes:` too. Do not reopen the scope for it.

Ask, with a recommendation; the developer chooses. If the answer is not available yet, record an
`O<n>` and carry on with everything that does not depend on it.

In a lite build, deferring has two destinations, someone else's system or Dropped, and a changed
requirement is rewritten in `1-scope.md` with a dated edit-log line naming the change and the
developer's yes: there is no *Agreed* cell to set back.

## Accept in a lite build

The **Acceptance** table starts as the design's Checks, copied with their ratings, and gains a
*Result* for each row ([../reference/lite.md](../reference/lite.md#results)):

- **Agent rows are yours.** Run the test or command that proves the row with `europa evidence`,
  so its output is quoted in `3-code.md`, and write a result that cites it. Do not ask the
  developer to look at these.
- **Developer rows are theirs.** Drive everything you can, tell them exactly what to do and what
  to look for, and record what they saw.
- **An agent row you cannot prove** is recorded as `Not checked: risk accepted (score n)`. Say so
  at the gate: the developer accepts that risk by signing off.

A check that code shows is needed and the design did not plan gets a new row, rated the same way.
If coding shows a rating was wrong — the logic turned out harder, or the change reaches data —
re-rate the row and say so in the edit log; a raised rating can move it to the developer.

## Commits

The agent does not commit. When the tests pass, run `europa suggest` and give the developer its
commits with `<what changed>` filled in, then carry on. Check its "check before committing" list:
run-time output belongs in `.gitignore`, not in a commit.

## Keep the documents true, not long

Fill in `3-code.md` as you go. It describes the iteration **as it is now**: when a section
changes, rewrite it. Corrections stacked under the thing they correct, struck-through rows and
renumbered issue lists turn a document into a log nobody can read. History belongs in one place,
the dated **Edit log** at the end, and in the iteration state file's *what changed during the
iteration*.

The **How it works** section is the learning material: the shape of the work, the subtle parts,
the parts that look wrong but are deliberate, where to start reading. Write it for someone
changing this code in six months.

## Comments and logging

Comments explain **why**, never what — the code already says what. Single line, terse; multi-line
blocks only for script headers and public API docs. Match the surrounding code's density.

Logging: debugging and errors only. No narration of normal operation, nothing added speculatively.
A watcher that polls every second logs failures, not polls.

## The gate: an accepted commit

Every Must in `takes:` has a real verdict in the acceptance table (C17), the tests pass, the
manual checks are recorded, and the developer has committed the work. In a lite build every Must
has a row, and every row a result its rating allows (C17, C31).

**Look at `git status` before asking.** Anything the work generates at run time — data stores,
caches, test output, bytecode — must be ignored, not committed. If the pending file count is far
larger than the work, something is not ignored.

The developer makes the commits; by the gate there should be nothing left to commit. Then:

```
~/.claude/skills/europa/scripts/europa check
```

Set `status: awaiting-signoff` in the iteration's state file, show the developer the test run and
the acceptance table, name the decisions they might disagree with and anything recorded as not
exercised, and stop. In a lite build, name every row recorded as a risk accepted, with its
score: signing off is how the developer accepts it, and `signoff` lists them again. Then follow
[../actions/signoff.md](../actions/signoff.md): the sign-off records the commit as the
iteration's `accepted:` (the build's, in a lite build), and refuses on a dirty tree, because code
nobody can check out again was not really accepted. Review runs in a fresh session on opus.
