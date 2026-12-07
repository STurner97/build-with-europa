# Phase 4 — Review

Deploy the iteration to a test environment if the project has one, confirm every document matches
what was actually built, bring the project's documentation up to date, run a final user acceptance
test, and write the next steps. Model: **opus**.

The iteration's code must be signed off: its commit accepted. In an **old flat build** review
covers the whole build: every M, S and C in `1-requirements.md`, and its sign-off moves the build
to its own publish.

In a **lite build** review covers the whole build too — every M, S and C in `1-scope.md` — from
the build's own `4-review.md`, and its sign-off leads to publish. Everything below holds, with
these differences:

- **Deployment** to a test environment is a section only when the project has a deploy step; add
  it then. Documents checked against reality and the project's documentation brought up to date
  are **one table**, *Documents brought up to date*, and what the build retired is a row in it.
- **Final acceptance covers only what review changed.** The developer accepted the working
  build at the code gate, so it is not accepted again: each fix made here gets a row, rated like
  any check, with a result its rating allows (C31). A review that changed nothing writes
  `None: review changed nothing.` instead; `check` refuses that line while an issue reads
  *Fixed* (C20).
- **Next steps** say what is left of this build, or that it is ready for publish. There is no
  later iteration: a defect in the build's own scope is fixed here or back in code, and anything
  else is recorded under *Issues found in review*.
- Aim for under 150 lines, evidence not counted.

This is the phase that makes the next piece of work cheaper. Everything here is written for
whoever picks this project up in six months, including you with no memory of today.

A fresh session reads the build's and the iteration's state files, `1-scope.md`, and the
iteration's `3-code.md` first; then each document as it comes to check it.

## Deploy to a test environment

Review's deploy puts the iteration where the final acceptance runs: a test or staging
environment, if the project has one. Going live, or packaging a distributable, is the build's
publish, once every iteration is through. It uses the project's own step, never one invented
here:

```
~/.claude/skills/europa/scripts/europa project deploy
```

- **A command** — run it.
- **`manual: …`** — the developer does it. Tell them which commit, and anything that must happen
  with it (configuration, a data step), wait until they say it is done, then check it arrived.
- **Nothing recorded** — ask the developer whether there is a test environment and how work
  gets there, and record the answer in `docs/project.md`. That is a project fact and it belongs
  there. A dash is a fine answer.

A test environment teammates also use is shared: say before deploying over what is there.

Record in `4-review.md` what went where, and **how to roll it back**. A deployment with no
recorded way back is not reviewed.

## Check every document against reality

Go through each of the iteration's documents — and the build's, where this iteration changed what
they say — and confirm each describes what was actually built, not what was planned. Where it
does not, correct the document: the code is the truth, and a design document that quietly lies is
worse than none.

| Document | Matches | Corrected |
|---|---|---|

This is the condition that makes sign-off mean something. An agent that skips it turns the whole
workflow into paperwork.

## Requirements met

Then go back to what the iteration took. Every id in `takes:` gets a row in **Requirements met**:
its verdict after code, its verdict **now**, on the reviewed commit, after any fix made here, and
anything **owed to publish**.

| # | Requirement | After code | Now | Owed to publish |
|---|---|---|---|---|

- *Now* is a real verdict, as in code: `Pass`, `Pass with a limit`, `Failed`, or `Not built`
  for a Should or Could left out. "Should still pass" is not a verdict. This verdict is what
  coverage counts at publish (C27): a requirement whose *Now* starts with "Fail" or "Not" is not
  met, and another iteration must take it, or the scope must move it to Won't-have.
- *Owed to publish* names what only the build delivered can prove: following the install notes
  on a clean machine, or a check on the live site once it is live. Code often writes "that is the
  publish phase's test"; this column is where that promise is kept, and `check` makes the build's
  delivery test carry a row for each one (C25). A dash when nothing is owed.
- A Must that is not met is a defect, not a footnote: size it under *Issues found in review*.

`check` refuses the sign-off while any requirement taken has no row or no verdict now (C24).

## Bring the existing documentation up to date

The iteration changed the project, so some of what the project says about itself is now untrue.
Find it and fix it — **all of it, inside the build folder and outside it.** Updating the
project's documentation is what this phase is for, so it needs no separate permission: do it, and
record each fix in the table in `4-review.md` so the developer can see what changed.

Read before editing: search the project's docs and comments for names, commands and claims the
iteration changed, rather than trusting memory of what you touched.

- **The project's own docs** — README, `docs/`, guides. Anything describing behaviour the
  iteration removed or changed.
- **`docs/project.md`** — if the stack, a command, or how a change reaches users changed. A stale
  brief fails `check`, deliberately.
- **Code comments that describe behaviour**, where the behaviour moved.
- **Binding decisions** — if this iteration established one that should bind future work, record
  it ([../actions/docs.md](../actions/docs.md), *decision*). A recorded decision is binding until
  the developer changes it.

**Then rewrite the iteration's own documents into current-state form.** They grow while the code
is written; before review is signed off, each should read as a description of what was built,
with its history in the edit log rather than threaded through the text.

## Issues found in review

Checking documents against reality finds real defects: a reply that claims something the code
does not do, a leftover tool that corrupts the data. Every one is **documented**, in the review's
issues list with its evidence, whatever happens to it next. Then size it and recommend:

| Size | What happens | Who decides |
|---|---|---|
| **Small** — a defect against agreed behaviour, a few lines, no design question | Fixed here, test first. Recorded as fixed after the accepted commit, and as not verified live until it is | The developer says yes |
| **Bigger, but this iteration's** — what it took is wrong or incomplete and the fix needs real coding: several components, a design change, or acceptance with the developer | **Back to code.** `europa phase 3-code --reopen` unsigns code and review, clears the accepted commit, and code runs again until a new commit is accepted | The developer, on your recommendation |
| **In the build's scope, not this iteration's** — another requirement's ground | **A later iteration**, which takes that requirement. Say so in *Next steps* | The developer, on your recommendation |
| **Outside the build's scope** — new behaviour, or a problem in something the build does not touch | **Not this build.** Amend the scope only if the developer wants it in this build; otherwise it stays recorded here, and `candidates` offers it when the next build is scoped. Never written as "a later build" | The developer, on your recommendation |

Recommend one, with the reason. Never fix a bigger issue in review because you were already in
the file — review that grows into coding is coding without acceptance.

## What this iteration retired

The design predicted what would become redundant. Record what was **actually** removed, and
anything predicted but still there — with why. Dead code that survived an iteration that was
supposed to delete it will survive forever unless it is named here.

## Final acceptance

Review changes things — documents, and sometimes code. So it ends with a **final user acceptance
test** on the reviewed commit: the developer runs the work as it now stands and judges it, the
same way as in code. You drive every command; they do what needs a person.

Run it on throwaway data where a step can delete or overwrite: a campaign, account or record made
for the test, never the developer's own unless they have a backup and say so.

Cover, at least: every fix made in review, anything code recorded as never exercised live, every
requirement whose verdict changed in *Requirements met*, and a smoke test of the main path —
including what earlier iterations built, where this one touched it. Record each in the **Final
acceptance** table with a real verdict. `check` refuses the sign-off on blanks or "not yet run"
(C20).

## Next steps

Write what comes next **inside this build**, in the **Next steps** section: what the next
iteration should take (requirements in the scope not yet met, and any this iteration left short),
in a recommended order with the reason — usually the riskiest unknown first. When every
requirement is met, say the build is ready for publish. `check` requires the section.

Never write the next *build's* scope here. Issues outside this build are recorded under *Issues
found in review*; whoever scopes the next build sees them as candidates and agrees them afresh.

## The gate

```
~/.claude/skills/europa/scripts/europa check
```

Documents match reality, the project's docs are current, the final acceptance passed, the next
steps are written. Run `europa suggest` and give the developer the commits (`<what changed>`
filled in) — review is signed off against a commit, so it must be committed first — then set
`status: awaiting-signoff` in the iteration's state file and put it to the developer. Then follow
[../actions/signoff.md](../actions/signoff.md).

Signing off review finishes the iteration and frees the build. Next is either another iteration
(`europa iteration new <slug>`, on opus) or, once every requirement is met, the build's publish
(`europa phase 5-publish`, on sonnet).
