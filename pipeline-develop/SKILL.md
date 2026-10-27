---
name: pipeline-develop
description: Phase 3 of the pipeline workflow — build the design in cycles of tests, implementation and acceptance testing with the developer, until the developer accepts the build. Use once a design is signed off, when a build's state file reads phase 3-development, or when asked to implement, build, code up, demo, test, walk through or get feedback on the work. Writes tests first, builds feature by feature, runs acceptance checks with the agent driving and the developer judging, and triages every piece of feedback into "do now" or "defer with a destination". Replaces the former pipeline-implement and pipeline-test.
model: sonnet
---

# Phase 3 — Development

**Load the `pipeline` skill first if you have not.** The design must be signed off.

Development is a cycle, not a sequence. Unit tests prove the code does what you meant; only the
developer running the thing proves it does what they meant, and the second kind of finding keeps
changing the first. So the phase loops until the developer signs off **the accepted commit**: the
code they have accepted, requirement by requirement. (Not a "beta": alpha, beta and full are stages
of a released version, which can span several builds. Releasing is out of scope here.)

A fresh session reads the state file, `2-design.md`'s feature plan and the parts of it the next
feature touches, and `3-development.md` if development has begun.

## Who does what

| | The developer | The agent (you) |
|---|---|---|
| Decides | Scope, priorities, design choices, what counts as accepted | Nothing that is theirs to decide |
| Does | Only what needs a person: an action in the running app, a look at a screen, a judgement | Everything else: tests, code, builds, running every command, recording results |
| Is asked | Choices with a recommendation, and what they saw | — |

You are this phase's agent, on Sonnet: the skill pins it for the turn it loads, and the
developer should switch the session with `/model sonnet` for the phase.

Never hand the developer a script to run and paste back. Run it yourself and tell them the exact
moment you need them: "submit the order form twice and tell me what the banner says", or
"press Next four times and tell me which screen you're on".

## Before the first cycle

**The stack.** Read `pipeline project stack`. If the brief records it, that is the answer and it is
binding; say so in one line and move on. Ask "new stack or existing?" only when the brief does not
know. On a new stack, agree it with the developer, install a boilerplate with its test tooling,
and record both in the development document and `docs/project.md`. On an existing stack, never
scaffold over it; if it has no test tooling, stand up test tooling only.

`docs/project.md` must record a working `test` command from now on — `check` fails without it.

**The feature plan.** Take it from `2-design.md`. A feature is a thin path through the whole system
that the developer can run and judge, including the real external system. If the design planned in
layers instead, raise it before building: a plan that reaches the real system last gives the
developer nothing to accept until everything exists, and the integration bugs arrive all at once.

**The version.** Design planned it, in the state file's `version:` and `stage:`. Stamp it where
the project keeps its version (`docs/development/VERSIONS.md` says where) in the first feature,
so every acceptance runs the number that will ship. `none` means there is nothing to stamp.

## The cycle, per feature

**1. Tests first.** Write the failing tests the feature must pass. Where code touches a system you
do not control, honour the design's seam: the adapter stays thin and gets a manual check instead.

**2. Implement and run the tests.** The project's own command, never one you invent:

```
~/.claude/skills/pipeline/scripts/pipeline project test
```

When a test fails, decide which is wrong before touching either. A wrong expectation is fixed in
the test, and the development document says so; a wrong behaviour is fixed in the code.

**Protect the developer's data.** Acceptance runs on a real system — the developer's own, or a
test environment teammates share — so a command that deletes or overwrites — a limit that
evicts, a restore that replaces, a cleanup — runs on throwaway data made for the test, or after
a backup you have taken and named. Say which before you run it. On a shared environment, other
people's data is never throwaway. A test that destroys the data it was meant to protect has cost
more than the bug.

**3. Acceptance with the developer.** Run the feature for real. You drive: build it, start it, issue
every command, read every result. The developer does the human parts and tells you what they see.
Record each requirement the feature covers in the acceptance table with how it was demonstrated and
a real verdict — `Pass`, `Pass with a limit`, `Failed` — never "should pass". Record manual checks
the same way. A check that could not be exercised is recorded as exactly that; the developer
decides whether it is acceptable.

**4. Triage every piece of feedback.** Into the feedback table, one of three ways:

- **Do it now** — a defect, or a change inside the agreed scope. Fix it test-first, back to step 1.
- **Defer it** — a new idea. It goes into the Won't-have list with a destination (`W<n>`, "a
  future build"). It is not built because it was small and you were already in the file.
- **Change a requirement** — the agreed scope was wrong. Amend the row in `1-requirements.md` in
  place, set its Agreed cell back to `proposed`, put the old wording and why in the edit log, and
  ask the developer to re-agree it; `check` refuses the next sign-off until they do. A new Must, a
  narrowed Must or a promoted Could all go this way. Do not reopen phase 1 for it.

Ask, with a recommendation; the developer chooses. If the answer is not available yet, record an
`O<n>` and carry on with everything that does not depend on it.

**5. Hand over and repeat.** The agent does not commit. At each green step, run `pipeline suggest`
and give the developer its commits with `<what changed>` filled in, then carry on to the next
feature, or the same one if acceptance failed. Check its "check before committing" list: run-time
output belongs in `.gitignore`, not in a commit.

## Keep the documents true, not long

Fill in `3-development.md` as you go. It describes the build **as it is now**: when a section
changes, rewrite it. Corrections stacked under the thing they correct, struck-through rows and
renumbered issue lists turn a document into a log nobody can read. History belongs in one place,
the dated **Edit log** at the end, and in the state file's *what changed during the build*.

The **How it works** section is the learning material: the shape of the build, the subtle parts,
the parts that look wrong but are deliberate, where to start reading. Write it for someone
changing this code in six months.

## Comments and logging

Comments explain **why**, never what — the code already says what. Single line, terse; multi-line
blocks only for script headers and public API docs. Match the surrounding code's density.

Logging: debugging and errors only. No narration of normal operation, nothing added speculatively.
A watcher that polls every second logs failures, not polls.

## The gate: an accepted commit

Every Must has a real verdict in the acceptance table, the tests pass, the manual checks are
recorded, and the developer has committed the build.

**Look at `git status` before asking.** Anything the build generates at run time — data stores,
caches, test output, bytecode — must be ignored, not committed. If the pending file count is far
larger than the work, something is not ignored.

The developer makes the commits; by the gate there should be nothing left to commit. Then:

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Set `status: awaiting-signoff`, show the developer the test run and the acceptance table, name the
decisions they might disagree with and anything recorded as not exercised, and stop. When they sign
off, `pipeline signoff` records the commit as `accepted:` in the state file. It refuses on a dirty
tree, because code nobody can check out again was not really accepted.
