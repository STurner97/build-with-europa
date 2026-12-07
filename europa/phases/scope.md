# Phase 1 — Scope

Turn an idea into an agreed, bounded scope: the problems the build solves, the outcomes it must
reach, the MoSCoW requirements that deliver them, and an explicit Won't-have list. Everything the
build delivers is decided here, and the developer signs it off. Model: **opus**.

```
~/.claude/skills/europa/scripts/europa status
```

If no build exists for this idea, start one, then enter the phase. First recommend which kind,
with the reason, and let the developer choose: **lite** (`--lite`) when the work is one feature
path in one area, a build made of iterations when it has parts they would want to run and judge
separately ([../reference/lite.md](../reference/lite.md#choosing-it)).

```
~/.claude/skills/europa/scripts/europa new <slug> [--lite] --title "…"
~/.claude/skills/europa/scripts/europa phase 1-scope
```

A fresh session reads the build's state file, then `docs/project.md`, then whatever the
candidates below point at. Nothing else from earlier builds unless a candidate needs it.

In an **old flat build** this phase is `1-requirements` and its document `1-requirements.md`: the
same conversation, without the outcomes table or the iteration plan.

In a **lite build** the conversation is the same; the document is shorter, and agreement differs:

- **No Outcomes and no Iteration plan.** For one piece of work the problem and the requirements
  say it. The Problem section carries why now.
- **Requirement rows have three cells** — id, requirement, accepted by — and no *Agreed*. The
  developer agrees the requirements **as a whole** when they sign the scope off; `check` does not
  ask row by row (no C22). Put every row to them all the same, and read the Won't-have list aloud.
- **A changed requirement** after sign-off: rewrite the row, and add a dated edit-log line naming
  the change and the developer's yes. No row goes back to `proposed`.
- **Won't-have goes to someone else's system, or Dropped.** A lite build has no later iteration;
  `check` refuses one (C8). If the work needs one, recommend promoting the build to one made of
  iterations (`europa promote`), now or in design: once code starts, it stays lite.
- Aim for under 150 lines ([../reference/lite.md](../reference/lite.md#length)).

## Start from the candidates

```
~/.claude/skills/europa/scripts/europa candidates
```

This quotes what the last finished build left behind: Won't-have rows still waiting, review
issues it did not take on, and its review's next steps. Together with the developer's own ideas,
these are the **candidates**. They are only candidates: no earlier build decides this one's scope.
Put them to the developer as a list, each with a suggested priority (Must, Should, Could, or
Won't with a destination) and the reason.

**Every candidate needs the developer's explicit yes before it becomes a requirement.** Suggest;
never assume. Where a candidate can be read two ways, write both readings out and ask which is
meant, because an agent's reading built and tested is how real data gets lost. A candidate the
developer turns down goes into the Won't-have list as Dropped, so `candidates` does not offer it
again.

The one exception is a **fix**: a defect against behaviour already agreed in an earlier build.
It may go in without a vote, marked `fix` in the Agreed column, and the developer still sees it
in the list.

## This is a conversation, not a form

Take the developer's initial idea and build on it. You are not transcribing a request; you are
helping them discover what they actually want. Ask about:

- Who hurts today, how, and what they cannot do at all right now
- What they have already tried or rejected, and why
- What "done" looks like from outside the code
- What they would happily live without if it bought them the rest sooner

**Teach, don't just deliver.** Ask open-ended questions about the choices being made. Where you
see two readings of a requirement, say so and let them choose rather than picking quietly.

In an existing codebase, **read its documentation and recorded decisions first** — `docs/`,
README, and `docs/project.md`. A decision already recorded is binding until the developer changes
it. A scope that contradicts a recorded decision must say so openly.

## What `1-scope.md` must contain

Fill in the template. Keep its structure; `check` reads it.

**1. Problems.** What is wrong now, for whom, and the evidence for it. More context is better: a
design can only push back coherently if the problem is stated strongly enough to argue against.
Then **why this build, and why now** — what it unblocks.

**2. Outcomes.** What is true for people when the build is live, one row each, tied to the
requirements that deliver it. An outcome no requirement delivers is a missing requirement; a
requirement that serves no outcome is a question to ask.

**3. Requirements, as numbered rows under MoSCoW headings.** Ids are stable for the whole build
and are referenced by every iteration, so never renumber:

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

When old builds are to be **adopted** into this one (see
[publish.md](publish.md#adopted-builds)), each requirement they already met names the build and
requirement that met it, as `<id>/<requirement>`: `ST261021.teacher-dashboard.01/M3`. That
citation is how coverage counts the adopted build's review.

**4. The Won't-have list, populated.** Not optional: `check` fails while it is empty. Name what
this build is **not** doing **and where it goes instead**:

- **a later iteration of this build** — it comes back in only by amending the scope, agreed
  again;
- **someone else's system** — another team, another tool;
- **Dropped**.

**Never "a later build".** Each build stands alone, and no build decides the scope of another;
`check` refuses a destination that names a build. What this build will not do is simply not in
it. If it matters later, it becomes a candidate when that build is scoped.

The Won't-have list is the only mechanism in this workflow that resists scope creep. Read it
aloud at the gate.

**5. Iteration plan.** Suggest how to split the work: which requirements each planned iteration
takes, in an order where each one leaves the developer something to run and judge. Put the
riskiest unknown in the first. The plan is **not part of the sign-off** and changes freely as
the work goes on; each iteration's own `takes:` is the record. Every M, S and C must end up met
by some iteration before publish.

If the whole scope fits one iteration, say so. A build is never demoted, so it carries on with
one iteration; recommend lite for work like it next time.

**6. Decisions taken in this phase.** Questions the developer answered, so design does not
reopen them.

**7. Research for the first design.** What should be investigated, and what each investigation
would settle. Be specific: "whether the payment provider can refund part of an order" beats
"refunds". This list is the input to the first iteration's design.

## Resisting scope creep here

Every idea that arrives mid-conversation goes somewhere explicit: into the MoSCoW list with a
priority, or into Won't-have with a destination. Nothing goes into a mental note.

The same holds after this phase. A requirement added or changed during an iteration is an
**amendment**: it goes into `1-scope.md` as `proposed`, the edit log says why, and the
iteration's next sign-off waits until the developer agrees it. An iteration cannot take a
requirement that is not in the scope (C29), so scope never grows through one quietly.

If the developer keeps adding Musts, say plainly what that does to the build and offer to move
some into a later iteration's plan, or to Won't-have. A scope where everything is a Must has not
been prioritised.

## Reopening the scope

`europa phase 1-scope --reopen` is for changing the scope's framing — its problems and outcomes.
It pauses the iteration in progress. A changed requirement does not need it: amend the row.

## The gate

```
~/.claude/skills/europa/scripts/europa check
```

Fix what it reports, run `europa suggest` and give the developer the commit for the documents
(with `<what changed>` filled in), then set `status: awaiting-signoff` in the build's state file.
Put the scope in front of the developer — problems, outcomes, the MoSCoW rows, **and the
Won't-have list, read aloud, because that is the part people skip** — with the suggested
iteration plan, and ask them to agree it. Then follow [../actions/signoff.md](../actions/signoff.md).

**Do not begin design until they have.** After the sign-off, the first iteration starts with
`europa iteration new <slug>`, in a fresh session on opus. In a lite build, design starts with
`europa phase 2-design`, on opus.
