# Phase 2 — Design

Research what the iteration takes, then design it: evidence-backed research, a design covering
core functionality, back end and stack, front end, data and every requirement taken, a feature
plan, and open push-back on anything research contradicts. No implementation code until the
developer approves it. Model: **opus**.

The scope must be signed off and the iteration started (`europa iteration new <slug>` creates its
folder and its `2-design.md`). A fresh session reads the build's state file, the iteration's
`0-iteration.md`, `1-scope.md` (its research list above all), earlier iterations' designs where
this one builds on them, and `docs/project.md`.

In an **old flat build** the design covers every Must in `1-requirements.md`, in the build's own
`2-design.md`; there is no `takes:`.

In a **lite build** (`europa phase 2-design` makes the build's own `2-design.md`) the design
covers every requirement in `1-scope.md`; there is no `takes:` and no feature plan. Research,
evidence, push-back, the stack, the constraints and the seam rule below all hold. What differs:

- **The design is one section**, *The design*, with sub-headings only where they help: what it
  does, the back end and stack, the front end if any, the data, and anything it removes.
- **Checks** replaces the feature plan and the manual checks: every check the build will need,
  one row each, **rated for likelihood and impact** with the *Who* the rating gives
  ([../reference/lite.md](../reference/lite.md#rated-checks)). Every Must has at least one row,
  keyed by its id (C31); a seam's manual checklist is rows here too. These rows are what code
  accepts against, so plan them as the developer would judge the work.
- **The last chance to promote.** If research shows the work has parts the developer would want
  to run and judge separately, recommend `europa promote` now: once code starts, the build stays
  lite.
- Aim for under 150 lines, evidence not counted.

## Choose what the iteration takes

Start from the scope's iteration plan. Agree with the developer which requirements this iteration
takes — the ids from `1-scope.md` — and record them in the iteration state file's `takes:` line:

```
takes: M1, M3, S2
```

Only ids in the scope can be taken (`check` C29). Choose a set the developer can run and judge
at the end of the iteration, not a layer. The set may change while the work goes on — update
`takes:` and the scope's iteration plan together — but every requirement must be met by some
iteration before publish. A requirement this iteration discovers it needs, and the scope lacks,
is an amendment to `1-scope.md`, agreed by the developer, never something taken quietly.

## Research comes first

Take the research topics from `1-scope.md` that bear on what the iteration takes, and anything
earlier iterations left open, and work through them before designing anything. Decide what data
would actually settle each question, then go and get it.

**Evidence, not assertion.** Every claim about a system you do not control — a library, a
platform, a binary, an API, another team's service — must quote the command and output that prove
it:

```
~/.claude/skills/europa/scripts/europa evidence <command>
```

This appends the command and its verbatim output to the iteration's design. A command that fails
is evidence too; it records the exit status rather than letting you retry quietly until something
passes. `check` requires at least one evidence block in the design (C10). The method, for a topic
that needs more than one command: [../reference/research.md](../reference/research.md).

## Push back openly

Research will sometimes contradict a requirement. When it does, **say so in the push-back section
with a revised MoSCoW priority** — do not quietly design something else. Quiet redesign is how a
developer ends up approving a document they have misread. A revised priority is an amendment to
`1-scope.md`, agreed again.

If a Must turns out to be infeasible, propose the split or the alternative, and let the developer
re-prioritise.

## The design document

Fill in `2-design.md` in the iteration's folder. Every section, except where noted:

1. **Core functionality** — what it does, in the developer's terms.
2. **Technical integration / back end** — the tech stack and the architectural pattern.
   **Consult the developer on the stack; do not choose it alone.** Read `europa project stack`
   first: in an existing project the stack is already decided and is binding. An earlier
   iteration's choices bind this one unless the developer changes them.
3. **User interface / front end** — only where the iteration has one. Delete the section if it
   does not; a required section with nothing to say trains everyone to write filler.
4. **Data** — what is stored, where, in what shape, and what happens to it on upgrade.
5. **How each requirement is met** — every id in `takes:` mapped to the component that satisfies
   it. `check` fails if one is never mentioned (C9).
6. **Feature plan** — the order code builds in, as features. See below.
7. **Manual checks** — see the seam rule below.
8. **What this iteration retires** — code, documents and tools this makes redundant. In an
   existing codebase what you can delete is often the biggest win, and nothing else in the
   workflow asks for it.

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

Code moves between writing, verifying and the developer accepting what was built, and each
feature is judged by the developer running it. So plan **features**, not layers: each feature is
a thin path through the whole system — including the real external system — that the developer
can run and accept on its own.

**Put the riskiest seam in the first feature.** Unit tests are blind exactly where your code
meets a system you do not control: how a shell passes arguments, what a payment provider
returns for a declined card, what a desktop app does to its own state on a reload. A plan that
builds every core component first and the adapter last gives the developer nothing to run until
everything exists, and the integration bugs then arrive together, after the tests are green.

For each feature, record the requirements it covers, the tests written first, and what the
developer will do to accept it.

## The gate

```
~/.claude/skills/europa/scripts/europa check
```

Run `europa suggest` and give the developer the commit for the design (with `<what changed>`
filled in). Then set `status: awaiting-signoff` in the iteration's state file and walk the
developer through the design — what it takes, any push-back, any stack choice, and the feature
plan. Ask them the open questions rather than answering them yourself. Then follow
[../actions/signoff.md](../actions/signoff.md).

In a lite build the gate is the design **and the rating of every check**: put the Checks table to
the developer row by row, say which rows they will run and which you will, and ask whether any
rating is wrong. A rating they raise moves the row to them. The design's state file is the
build's `0-build.md`.

**Do not write implementation code until they approve it.** Code runs in a fresh session on
sonnet: `europa phase 3-code`.
