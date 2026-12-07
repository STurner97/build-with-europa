# Phase 2: Design

Research what the iteration takes, then design it: evidence-backed research, a design that covers
every requirement taken, a feature plan, and open push-back on anything research contradicts. No
implementation code until the developer approves it. Model: **opus**.

`europa iteration new <slug>` creates the iteration's folder and its `2-design.md`. A fresh
session reads the build's and the iteration's state files, `1-scope.md` (its research list above
all), earlier iterations' designs this one builds on, and `docs/project.md`. In an **old flat
build** the design covers every Must in `1-requirements.md`, and there is no `takes:`.

## Choose what the iteration takes

Start from the scope's iteration plan and agree with the developer which requirements this
iteration takes: a set they can run and judge at the end, not a layer. Record the ids in the
iteration's state file, `takes: M1, M3, S2`. Only ids in the scope (C29). The set may change as
the work goes on: update `takes:` and the scope's plan together. A requirement the scope lacks
is an amendment to `1-scope.md`, never taken quietly.

## Research first

Work through the scope's research topics that bear on this iteration, and anything earlier
iterations left open, before designing. Every claim about a system you do not control is backed
by `europa evidence <command>`, which appends the command and its verbatim output to the design;
`check` needs at least one evidence block (C10). Method: [../reference/research.md](../reference/research.md).

## Push back openly

When research contradicts a requirement, say so in the push-back section with a revised MoSCoW
priority; never quietly design something else, or the developer approves a document they have
misread. If a Must is infeasible, propose the split or the alternative. A revised priority is an
amendment to `1-scope.md`, agreed again.

## The design document

1. **Core functionality**: what it does, in the developer's terms.
2. **Technical integration / back end**: the stack and the architectural pattern. Read
   `europa project stack` first: an existing project's stack is binding, and so are earlier
   iterations' choices. **Agree a stack with the developer; never choose it alone.**
3. **User interface / front end**, only where there is one; otherwise delete the section.
4. **Data**: what is stored, where, in what shape, and what happens to it on upgrade.
5. **How each requirement is met**: every id in `takes:` mapped to its component (C9).
6. **Feature plan**: see below.
7. **Manual checks**: the seam rule below.
8. **What this iteration retires**: code, documents and tools it makes redundant. Deleting is
   often the biggest win.

The design must be SOLID, DRY, human-readable (people first, agents second) and ready for future
development.

**The seam rule.** Tests drive the design. Where code touches a system you do not control,
invert the dependency: define the interface in your code, keep the adapter too thin to hold
logic worth testing, and list a manual checklist for it. "It cannot be tested" is a design
result, not an excuse to fake a test or mock a whole external system.

**The feature plan.** Plan **features, not layers**: each a thin path through the whole system,
including the real external system, that the developer can run and accept on its own. **Put the
riskiest seam first**: unit tests are blind exactly where code meets a system you do not
control, and a plan that builds the adapter last delivers every integration bug at once, after
the tests are green. For each feature: the requirements it covers, the tests written first, and
how the developer will accept it.

## Lite builds

`europa phase 2-design` makes the build's own `2-design.md`, covering every requirement in the
scope; no `takes:` and no feature plan. Research, evidence, push-back, the stack, the
constraints and the seam rule all hold. What differs:

- **The design is one section**, sub-headed only where it helps: what it does, back end and
  stack, front end, data, anything it removes.
- **Checks** replaces the feature plan and the manual checks: every check the build will need,
  **rated for likelihood and impact**, with the *Who* the rating gives
  ([../reference/lite.md](../reference/lite.md#rated-checks)). Every Must has a row keyed by its
  id (C31), and a seam's manual checklist becomes rows here. Code accepts against these rows, so plan them as the developer would judge the work.
- **The last chance to promote.** If the work turns out to have parts the developer would want
  to run and judge separately, recommend `europa promote` now; once code starts, it stays lite.
- Aim for under 150 lines, evidence not counted.

## The gate

Walk the developer through what the iteration takes, any push-back, any stack choice and the
feature plan, and ask the open questions rather than answering them yourself. In a lite build,
put the Checks table row by row: which rows they will run, which you will, and whether any
rating is wrong (a rating they raise moves the row to them). Then [sign-off](../actions/signoff.md).
No implementation code until they approve.
