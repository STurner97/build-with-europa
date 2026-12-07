---
name: pipeline-requirements
description: Phase 1 of the pipeline workflow — turn an idea into an agreed, bounded scope. Use when a developer describes something they want built and the scope is not yet written down: "I want to build", "I have an idea", "can we add", "it should be able to", or when a build's state file reads phase 1-requirements. Produces a numbered MoSCoW requirement list, the problem context behind it, an explicit Won't-have list, and the research topics the design phase needs. Use before any design or code.
model: opus
---

# Phase 1 — Requirements

**Load the `pipeline` skill first if you have not.** Then:

```
~/.claude/skills/pipeline/scripts/pipeline status
```

If no build exists for this idea, ask the developer whether it is `small` or `standard` (see the
size gate), then `pipeline new <slug> --title "…"` and `pipeline phase 1-requirements`.

A fresh session reads the state file, then `docs/project.md`, then whatever the candidates below
point at. Nothing else from earlier builds unless a candidate needs it.

## Start from the candidates

```
~/.claude/skills/pipeline/scripts/pipeline candidates
```

This quotes what the last finished build left behind: the Won't-have rows still waiting for a
build, the review issues sent to a new build, and the review's next steps. Together with the
developer's own ideas, these are the **candidates**. Put them to the developer as a list, each
with a suggested priority (Must, Should, Could, or Won't with a destination) and the reason.

**Every candidate needs the developer's explicit yes before it becomes a requirement.** Suggest;
never assume. Where a candidate can be read two ways, write both readings out and ask which is
meant, because an agent's reading built and tested is how real data gets lost. A candidate the
developer turns down goes into the Won't-have list as Dropped or with its new destination, so
the next build's `candidates` does not offer it again.

The one exception is a **fix**: a defect against behaviour already agreed in an earlier build.
It may go in without a vote, marked `fix` in the Agreed column, and the developer still sees it
in the list.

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

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Fix what it reports, run `pipeline suggest` and give the developer the commit for the documents
(with `<what changed>` filled in), then set `status: awaiting-signoff`, put the MoSCoW list in front of the
developer — **including the Won't-have list, read aloud, because that is the part people skip** —
and ask them to agree it.

**Do not begin design until they have.** When they do:

```
~/.claude/skills/pipeline/scripts/pipeline signoff
```
