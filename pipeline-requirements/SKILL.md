---
name: pipeline-requirements
description: Phase 1 of a pipeline build — turn part of a version's scope into an agreed, bounded build. Use when a developer describes something they want built and the scope is not yet written down: "I want to build", "I have an idea", "can we add", "it should be able to", or when a build's state file reads phase 1-requirements. Produces a numbered MoSCoW requirement list, the problem context behind it, an explicit Won't-have list, the research topics the design phase needs, and the version's scope kept up to date. Use before any design or code.
model: opus
---

# Phase 1 — Requirements

**Load the `pipeline` skill first if you have not.** Then `pipeline status`. No version on this
branch: `/pipeline-version` first.

No build open for this work: agree a **build name** with the developer (lowercase words joined
by hyphens; suggest one, they choose), then `pipeline new <build-name> --title "…"`. It creates
the build's state file and `1-requirements.md`; link both.

A fresh session reads `version.md`, the build's `0-build.md`, then `docs/project.md`. From earlier
builds in the version, only the *Next steps* of the latest `4-review.md`.

## Start from the version's scope

`version.md`'s *Scope* lists the features this version is meant to deliver, and the previous
build's *Next steps* says what it recommends next. Together with the developer's own ideas, these
are the **candidates**. Put them to the developer as a list, each with a suggested priority and
the reason. Rows this build takes get their scope *Status* set to this build (`02-insights`).

**Every candidate needs the developer's explicit yes before it becomes a requirement.** Suggest;
never assume. Where a candidate can be read two ways, write both readings and ask. A **fix** —
a defect against behaviour already agreed — may go in without a vote, marked `fix` in Agreed.

**Feed the scope back.** Anything agreed for this version but not this build goes into the
version's *Scope* as a new row, `planned`, for a later build. Anything not for this version at
all goes into this build's Won't-have list with its destination (a later version, or dropped).
That is how the scope of a version grows as builds are scoped, since nobody knows it up front.

## This is a conversation, not a form

Begin a conversation with the developer to take their initial idea and build on it. You are not
transcribing a request; you are helping them discover what they actually want. Ask about:

- Who hurts today, how, and what they cannot do at all right now
- What they have already tried or rejected, and why
- What "done" looks like from outside the code
- What they would happily live without if it bought them the rest sooner

**Teach, don't just deliver.** Ask open-ended questions about the choices being made. Where you
see two readings of a requirement, say so and let them choose rather than picking quietly.

In an existing codebase, **read its documentation and recorded decisions first** — `docs/`,
README, and `docs/project.md`. A decision already recorded is binding until the developer changes
it. Requirements that contradict a recorded decision must say so openly.

## What the document must contain

Fill in `1-requirements.md`. Keep its structure; `check` reads it.

**1. The problem.** What problems the feature aims to solve. More context is better. A design
phase can only push back coherently if the problem statement is strong enough to argue against.

**2. Why this build, and why now.** What it unblocks.

**3. Scope, as a numbered list under MoSCoW headings.** Ids are stable for the whole build and are
referenced by every later phase, so never renumber:

- `M1`, `M2`, … under **Must have**
- `S1`, `S2`, … under **Should have**
- `C1`, `C2`, … under **Could have**
- `W1`, `W2`, … under **Won't have — in this build**

Each row has four cells: the id, the **requirement**, how it is **accepted by** the developer,
and when it was **agreed**. One requirement per row, each one testable — if you cannot fill in
*Accepted by*, it is not a requirement yet. *Agreed* is `proposed` until the developer says yes,
then the date; `fix` for a defect fix. `check` refuses the sign-off while any row is proposed.

The requirement cell holds the current text only. When a requirement is amended, rewrite it,
add "(amended YYYY-MM-DD)", and put the old wording and the reason in the edit log.

**4. The Won't-have list, populated.** This is not optional and `check` fails while it is empty.
Name what this build is **not** doing **and where it goes instead** — a later build, a different
tool, or dropped. It is the only mechanism in this workflow that resists scope creep.

**5. Decisions taken in this phase.** Questions the developer answered, so design does not reopen
them.

**6. Research for the design phase.** What should be investigated, and what each investigation
would settle. Be specific: "whether the payment provider can refund part of an order" beats
"refunds", and "whether the autosave interval can be changed while the app runs" beats
"saving". This list is the input to `pipeline-design`.

## Resisting scope creep here

Every idea that arrives mid-conversation goes somewhere explicit: into the MoSCoW list with a
priority, or into Won't-have with a destination. Nothing goes into a mental note.

The same holds after this phase. A requirement added or changed during development or review
goes in as `proposed`, and the phase cannot be signed off until the developer agrees it.

If the developer keeps adding Musts, say plainly what that does to the build and offer the split.
A requirements list where everything is a Must is a list that has not been prioritised.

## The gate

Set `status: awaiting-signoff`, run `pipeline check`, fix what it reports, and put the gate to the
developer as `pipeline-signoff` describes: the 🚦 banner, then the MoSCoW list — **including the
Won't-have list, read aloud, because that is the part people skip** — and the scope rows you
added to the version, linked. No commit is needed here; the build is committed at review.

**Do not begin design until they agree.** Then `pipeline signoff`, and pass on its ✅ banner.
