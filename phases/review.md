# Phase 4: Review

Put the iteration where final acceptance runs, make every document match what was built, bring
the project's documentation up to date, run a final acceptance, and write the next steps. This
is the phase that makes the next piece of work cheaper: write for whoever picks the project up
in six months. Model: **opus**.

A fresh session reads the build's and the iteration's state files, `1-scope.md` and the
iteration's `3-code.md`, then each document as it checks it. In an **old flat build** review
covers every M, S and C in `1-requirements.md`, and leads to its own publish.

## Deploy to a test environment

Only where the project has one; going live is publish. Use the project's own step,
`europa project deploy`:

- **A command**: run it.
- **`manual: …`**: the developer does it. Tell them which commit and anything that goes with
  it, wait until they say it is done, then check it arrived.
- **Nothing recorded**: ask whether there is a test environment and how work gets there, and
  record the answer in `docs/project.md`. A dash is a fine answer.

On a shared environment, say before deploying over what is there. Record what went where and
**how to roll it back**.

## Documents against reality

Check each of the iteration's documents, and the build's where this iteration changed what they
say, against what was built. Where one differs, correct it: the code is the truth. Record each in
the table (`| Document | Matches | Corrected |`). Skipping this turns the workflow into
paperwork.

## Requirements met

Every id in `takes:` gets a row: its verdict after code, its verdict **now** on the reviewed
commit, and anything **owed to publish** (C24).

- *Now* is a real verdict: `Pass`, `Pass with a limit`, `Failed`, or `Not built` for a Should
  or Could left out. Coverage counts it (C27): a *Now* starting "Fail" or "Not" is unmet, and
  another iteration must take it or the scope must move it to Won't-have.
- *Owed to publish* names what only the delivered build can prove, such as install notes on a
  clean machine or a live check; publish's delivery test must carry a row for each (C25). A dash
  when nothing is owed.
- An unmet Must is a defect: size it under *Issues found in review*.

## The project's documentation

The iteration made some of what the project says about itself untrue. Find and fix all of it,
inside the build folder and out, and record each fix in `4-review.md`; this needs no separate
permission. Search for the names, commands and claims the iteration changed rather than trusting
memory: the README and `docs/`, `docs/project.md` (a stale brief fails `check`), code comments
describing behaviour that moved, and binding decisions this iteration set
([../actions/docs.md](../actions/docs.md#europa-docs-decision)). Then rewrite the iteration's
own documents into current-state form, with history only in their edit logs.

## Code standards

When the build's `standards:` is `on`, audit the code this iteration changed against the design
patterns and the code standards: [audit](../actions/audit.md) steps 1 to 3, over the
iteration's own diff. Each shortfall is an issue below, sized and handled like any other.

## Issues found in review

Document every defect found, with its evidence, then size it and recommend; the developer
decides:

| Size | What happens |
|---|---|
| **Small**: against agreed behaviour, a few lines, no design question | Fixed here, test first; not verified live until it is |
| **Bigger, but this iteration's**: needs real coding, a design change, or acceptance | Back to code: `europa phase 3-code --reopen` unsigns code and review and clears the accepted commit |
| **In the scope, not this iteration's** | A later iteration takes it; say so in *Next steps* |
| **Outside the scope** | Recorded here, where `candidates` offers it to the next build. Amend the scope only if the developer wants it in this build. Never "a later build" |

Never fix a bigger issue in review because you were in the file: that is coding without
acceptance.

## What this iteration retired

What was actually removed, and anything the design predicted would go that is still there, with
why. Dead code not named here survives forever.

## Final acceptance

Review changes things, so it ends with a **final acceptance** on the reviewed commit: the
developer runs the work as it now stands, you drive. Use throwaway data wherever a step can
delete or overwrite. Cover at least every fix made in review, anything code never exercised
live, every requirement whose verdict changed, and a smoke test of the main path, including
earlier iterations' work this one touched. Each gets a real verdict (C20).

## Next steps

What comes next **inside this build**: what the next iteration should take, in order with the
reason, or that the build is ready for publish. Never the next build's scope.

## Lite builds

Review covers every M, S and C in `1-scope.md`, from the build's own `4-review.md`, and leads to
publish. Differences:

- **Deployment** is a section only when the project has a deploy step. Documents against reality
  and the project's documentation are **one table**, *Documents brought up to date*; what was
  retired is a row in it.
- **Final acceptance covers only what review changed**: the developer accepted the working build
  at the code gate. Each fix made here gets a rated row with a result its rating allows (C31).
  With no fix, write `None: review changed nothing.`; `check` refuses it while an issue reads
  *Fixed* (C20).
- **Next steps** say what is left, or that it is ready for publish. With no later iteration, a
  defect in scope is fixed here or back in code.
- Aim for under 150 lines, evidence not counted.

## The gate

Review is signed off against a commit. Put to the developer the corrections, the documentation
fixes, the final acceptance and the next steps; then [sign-off](../actions/signoff.md). Signing
off finishes the iteration: next is another iteration (opus) or, once every requirement is met,
`europa phase 5-publish` (sonnet).
