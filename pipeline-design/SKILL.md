---
name: pipeline-design
description: Phase 2 of a pipeline build — research the requirements for feasibility, then design the system. Use once requirements are signed off, when a build's state file reads phase 2-design, or when asked to plan, design, or research how something should be built. Produces evidence-backed research, a design document covering core functionality, back end and stack, front end, data and every Must requirement, and open push-back on anything research contradicts. Use before writing any implementation code.
model: opus
---

# Phase 2 — Design

**Load the `pipeline` skill first if you have not.** Requirements must be signed off; `pipeline
phase 2-design` refuses otherwise, and that refusal is correct.

A fresh session reads the state file, `1-requirements.md` (its research list above all) and
`docs/project.md`; `version.md` only for what the version is for. Earlier builds only where a
research topic points at them.

## Research comes first

Take the research topics from `1-requirements.md` and work through them before designing
anything. Decide what data would actually settle each question, then go and get it.

**Evidence, not assertion.** Every claim about a system you do not control — a library, a
platform, a binary, an API, another team's service — must quote the command and output that prove
it:

```
~/.claude/skills/pipeline/scripts/pipeline evidence <command>
```

This appends the command and its verbatim output to the design document. A command that fails is
evidence too; it records the exit status rather than letting you retry quietly until something
passes. `check` requires at least one evidence block in the design, and that check is the only
thing making this rule more than a hope.

Use `pipeline-research` for the method when a topic needs more than a single command.

## Push back openly

Research will sometimes contradict a requirement. When it does, **say so in the push-back section
with a revised MoSCoW priority** — do not quietly design something else. Quiet redesign is how an
developer ends up approving a document they have misread.

If a Must turns out to be infeasible, propose the split or the alternative, and let the developer
re-prioritise.

## The design document

Fill in `2-design.md`. Every section, except where noted:

1. **Core functionality** — what it does, in the developer's terms.
2. **Technical integration / back end** — the tech stack and the architectural pattern.
   **Consult the developer on the stack; do not choose it alone.** Read `pipeline project stack`
   first: in an existing project the stack is already decided and is binding.
3. **User interface / front end** — only where the build has one. Delete the section if it does
   not; a required section with nothing to say trains everyone to write filler.
4. **Data** — what is stored, where, in what shape, and what happens to it on upgrade.
5. **How each requirement is met** — every Must id mapped to the component that satisfies it.
   `check` fails if a Must is never mentioned.
6. **Feature plan** — the order development builds in, as features. See below.
7. **Manual checks** — see the seam rule below.
8. **What this build retires** — code, documents and tools this makes redundant. In an existing
   codebase what you can delete is often the biggest win, and nothing else in the workflow asks
   for it.

## The developer decides the shape

**Architecture, the front end, and names** — of components, screens, tables, endpoints — are the
developer's decisions. For each, put the options with a recommendation and the trade-off, and
record what they chose in the design. Do not settle one by writing it into the document first.

## Architectural constraints

These are constraints the document must satisfy, not steps that follow it:

- **SOLID**
- **DRY**
- **Human-readable and maintainable** — people first, agents second
- **Prepared for future development**, i.e. scalable

## Test-driven development, and the seam rule

Maintainable and testable code is the best code, so tests drive the design.

Where code cannot be unit tested because it touches a system you do not control, **invert the
dependency**: define the interface in your own code, keep the adapter thin enough to hold no
logic worth testing, and record a manual checklist for the adapter in the manual-checks section.

"It cannot be tested" is a design result, not an excuse. An agent without this rule fakes a test,
tries to mock an entire external system, or stalls.

## The feature plan

Development runs in cycles, and each cycle ends with the developer running what was built and
judging it. So plan **features**, not layers: each feature is a thin path through the whole
system — including the real external system — that the developer can run and accept on its own.

**Put the riskiest seam in the first feature.** Unit tests are blind exactly where your code
meets a system you do not control: how a shell passes arguments, what a payment provider
returns for a declined card, what a desktop app does to its own state on a reload. A plan that
builds every core component first and the adapter last gives the developer nothing to run until
everything exists, and the integration bugs then arrive together, after the tests are green.

For each feature, record the requirements it covers, the tests written first, and what the developer
will do to accept it.

## The gate

Set `status: awaiting-signoff`, run `pipeline check`, and put the gate to the developer as
`pipeline-signoff` describes: the 🚦 banner, then the design walked through — especially any
push-back, the architecture and front-end choices, and the feature plan. Ask the open questions
rather than answering them yourself. No commit is needed here; the build is committed at review.

**Do not write implementation code until they approve it.** Then `pipeline signoff`, and pass on
its ✅ banner.
