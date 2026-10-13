---
name: pipeline-requirements
description: Phase 1 of the pipeline workflow — turn an idea into an agreed, bounded scope. Use when an architect describes something they want built and the scope is not yet written down: "I want to build", "I have an idea", "can we add", "it should be able to", or when a build's state file reads phase 1-requirements. Produces a numbered MoSCoW requirement list, the problem context behind it, an explicit Won't-have list, and the research topics the design phase needs. Use before any design or code.
model: opus
---

# Phase 1 — Requirements

**Load the `pipeline` skill first if you have not.** Then:

```
~/.claude/skills/pipeline/scripts/pipeline status
```

If no build exists for this idea, ask the architect whether it is `small` or `standard` (see the
size gate), then `pipeline new <slug> --title "…"` and `pipeline phase 1-requirements`.

## This is a conversation, not a form

Begin a conversation with the architect to take their initial idea and build on it. You are not
transcribing a request; you are helping them discover what they actually want. Ask about:

- Who hurts today, how, and what they cannot do at all right now
- What they have already tried or rejected, and why
- What "done" looks like from outside the code
- What they would happily live without if it bought them the rest sooner

**Teach, don't just deliver.** Ask open-ended questions about the choices being made. Where you
see two readings of a requirement, say so and let them choose rather than picking quietly.

In an existing codebase, **read its documentation and recorded decisions first** — `docs/`,
README, and `docs/project.md`. A decision already recorded is binding until the architect changes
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

Rows must start `| M1 |` and carry real text. One requirement per row, each one testable — if you
cannot say how the architect would accept it in development, it is not a requirement yet.

**4. The Won't-have list, populated.** This is not optional and `check` fails while it is empty.
Name what this build is **not** doing **and where it goes instead** — a later build, a different
tool, or dropped. It is the only mechanism in this workflow that resists scope creep.

**5. Decisions taken in this phase.** Questions the architect answered, so design does not reopen
them.

**6. Research for the design phase.** What should be investigated, and what each investigation
would settle. Be specific: "whether the game's autosave interval can be set at run time" beats
"save behaviour". This list is the input to `pipeline-design`.

## Resisting scope creep here

Every idea that arrives mid-conversation goes somewhere explicit: into the MoSCoW list with a
priority, or into Won't-have with a destination. Nothing goes into a mental note.

If the architect keeps adding Musts, say plainly what that does to the build and offer the split.
A requirements list where everything is a Must is a list that has not been prioritised.

## The gate

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Fix what it reports, then set `status: awaiting-signoff`, put the MoSCoW list in front of the
architect — **including the Won't-have list, read aloud, because that is the part people skip** —
and ask them to agree it.

**Do not begin design until they have.** When they do:

```
~/.claude/skills/pipeline/scripts/pipeline signoff
```
