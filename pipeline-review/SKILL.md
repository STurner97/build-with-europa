---
name: pipeline-review
description: Phase 4 of the pipeline workflow — deploy the build if the project deploys, confirm every document matches what was actually built, bring all the project's documentation up to date, run a final user acceptance test, and write the next steps. Use once development is signed off and the build accepted, when a build's state file reads phase 4-review, or when asked to deploy, ship, wrap up, or write up finished work. Use before publishing or considering any build finished.
model: opus
---

# Phase 4 — Review

**Load the `pipeline` skill first if you have not.** Development must be signed off: the build accepted.

This is the phase that makes the next build cheaper. Everything here is written for whoever picks
this project up in six months, including you with no memory of today.

## Deploy

Deployment is an ordinary act performed with the project's own command, never one invented here:

```
~/.claude/skills/pipeline/scripts/pipeline project deploy
```

If the brief records no deploy command, ask the architect what deploying means for this project
and record the answer in `docs/project.md`. That is a project fact and it belongs there.

Record in `4-review.md` what went where, and **how to roll it back**. A deployment with no
recorded way back is not reviewed.

## Check every document against reality

Go through each phase document and confirm it describes what was actually built, not what was
planned. Where it does not, correct the document — the build is the truth, and a design document
that quietly lies is worse than none.

| Document | Matches | Corrected |
|---|---|---|

This is the condition that makes sign-off mean something. An agent that skips it turns the whole
workflow into paperwork.

## Bring the existing documentation up to date

The build changed the project, so some of what the project says about itself is now untrue. Find
it and fix it — **all of it, inside the build folder and outside it.** Updating the project's
documentation is what this phase is for, so it needs no separate permission: do it, and record
each fix in the table in `4-review.md` so the architect can see what changed.

Read before editing: search the project's docs and comments for names, commands and claims the
build changed, rather than trusting memory of what you touched.

- **The project's own docs** — README, `docs/`, guides. Anything describing behaviour the build
  removed or changed.
- **`docs/project.md`** — if the stack, test, build, lint or deploy command changed. A stale brief
  fails `check`, deliberately.
- **Code comments that describe behaviour**, where the behaviour moved.
- **Binding decisions** — if this build established one that should bind future work, record it
  with `pipeline-docs decision`. A recorded decision is binding until the architect changes it.

**Then rewrite the build's own documents into current-state form.** Development documents grow
during the cycles; before the build is tagged, each one should read as a description of what was
built, with its history in the changelog rather than threaded through the text. The next person to
open them is reading to understand the build, not to relive it.

Use `pipeline-docs project` for the brief's mechanics.

## Issues found in review

Checking documents against reality finds real defects: a reply that claims something the code
does not do, a leftover tool that corrupts the build's data. Every one is **documented**, in the
review's issues list with its evidence, whatever happens to it next. Then size it and recommend:

| Size | What happens | Who decides |
|---|---|---|
| **Small** — a defect against agreed behaviour, a few lines, no design question | Fixed here, test first. Recorded as fixed after the accepted commit, and as not verified live until it is | The architect says yes |
| **Bigger, but this build's scope** — the agreed behaviour is wrong or incomplete and the fix needs real development: several components, a design change, or acceptance with the architect | **Back to development.** `pipeline phase 3-development --reopen` unsigns development and review, clears the accepted commit, and the cycle runs again until a new commit is accepted | The architect, on your recommendation |
| **Outside this build's scope** — new behaviour, or a problem in something the build did not touch | **A new build.** Into the Won't-have list with a destination, and into the next build's requirements | The architect, on your recommendation |

Recommend one, with the reason. The question to answer is whether the build as accepted is still
worth tagging: if it does what was agreed and the issue is new ground, tag it and open a new build;
if it does not do what was agreed, it goes back to development. Never fix a bigger issue in review
because you were already in the file — review that grows into development is development without
acceptance.

## What this build retired

The design predicted what would become redundant. Record what was **actually** removed, and
anything predicted but still there — with why. Dead code that survived a build that was supposed
to delete it will survive forever unless it is named here.

## Final acceptance

Review changes things — documents, and sometimes code. So it ends with a **final user acceptance
test** on the reviewed commit: the architect runs the build as it now stands and judges it, the same
way as in development. You drive every command; they do what needs a person.

Cover, at least: every fix made in review, anything development recorded as never exercised live,
and a smoke test of the build's main path. Record each in the **Final acceptance** table with a real
verdict. `check` refuses the sign-off on blanks or "not yet run".

## Next steps

Write what the next build should be, in the **Next steps** section: the Won't-have items with this
build as their source, issues sent to a new build, and what the review showed is missing. Recommend
an order, with the reason — usually the riskiest unknown first. `check` requires the section.

## The gate

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Documents match reality, the project's docs are current, the final acceptance passed, the next
steps are written. Commit (per `pipeline-git`) — review is signed off against a commit — then put it
to the architect. When they sign off, `pipeline signoff` records it and the build moves to
**`5-publish`** (`pipeline-publish`), which completes and tags it.

The model for this phase is Opus; the next, publish, is Sonnet. Tell the architect when the phase
changes so they can switch with `/model`.
