# Phase 1: Scope

Turn an idea into an agreed, bounded scope: the problems the build solves, the outcomes it must
reach, the MoSCoW requirements that deliver them, and an explicit Won't-have list. Model: **opus**.

If no build exists for this idea, recommend lite or iterations with the reason
([../reference/lite.md](../reference/lite.md#choosing-it)), and let the developer choose. Then,
immediately before `new`, check for a newer Europa:

```
~/.claude/skills/europa/scripts/europa update --check
```

It never pulls, and a line ending `carrying on` means go on to `new`. When it prints a
`git -C … pull --ff-only` command, show the developer the newer commits and offer to update
Europa first. Only that case offers a pull: one that says `no pull offered` is reported, not
acted on. If the developer agrees, run that exact command. After a successful pull, read
`~/.claude/skills/europa/SKILL.md` and this file again with the file-reading tool, and any
other Europa file already read in this session, so the updated rules apply in this session.
The dispatcher and files not yet read need nothing more. Whether or not Europa was updated:

```
~/.claude/skills/europa/scripts/europa new <slug> [--lite] --title "…"
~/.claude/skills/europa/scripts/europa phase 1-scope
```

A fresh session reads the build's state file, `docs/project.md`, whatever the candidates point
at, and the earlier builds `europa history` finds for the idea. In an **old flat build**
this phase is `1-requirements`, with no outcomes or iteration plan.

## Start from the candidates

```
~/.claude/skills/europa/scripts/europa candidates
```

It quotes what the last finished build left: open Won't-haves, review issues it did not take
on, code-standards groups its designs left as candidates, and its next steps. With the
developer's own ideas, these are **candidates**, not scope. Put them as a list, each with a
suggested priority (Must, Should, Could, or Won't with a destination) and the reason. **Each
needs the developer's explicit yes** before it becomes a requirement. One they turn down goes
into Won't-have as Dropped, so it is not offered again. The exception is a **fix**, a defect
against behaviour an earlier build agreed: it goes in marked `fix` in the Agreed column, still
shown to the developer.

## Earlier work in the same area

`candidates` covers only the last finished build. Before you propose a requirement, find every
build that worked where this idea will:

```
~/.claude/skills/europa/scripts/europa history <path or word>...
```

Give it the folders and files the idea will change, and the words a document about it would
use ("waitlist", not "students"). Prefer paths: a broad word matches most builds. For each
build it lists, read its scope's Won't-have, its design's decisions, and the code document's
*How it works*. A requirement that reverses an earlier decision, or brings back something
an earlier build dropped, says so openly, with that build's reason; the developer decides. When
history finds nothing, say so: the area has no recorded design.

## A conversation, not a form

Help the developer discover what they actually want. Ask who hurts today and how, what they have
tried or rejected, what "done" looks like from outside the code, and what they would live
without to get the rest sooner. Where a requirement reads two ways, say so and let them choose.
A scope that contradicts a recorded decision says so openly.

## What `1-scope.md` contains

Fill in the template; keep its structure, because `check` reads it.

1. **Problems.** What is wrong now, for whom, and the evidence. State it strongly enough for a
   design to argue against. Then why this build, and why now.
2. **Outcomes.** What is true for people once it is live, each tied to the requirements that
   deliver it. An outcome with no requirement is a missing requirement; a requirement with no
   outcome is a question to ask.
3. **Requirements**, as rows under MoSCoW headings: `M1…` Must, `S1…` Should, `C1…` Could,
   `W1…` Won't. Ids are stable for the whole build; never renumber. Each row: the id, the
   requirement, how the developer **accepts** it, and when it was **agreed** (`proposed` until
   their yes, then the date; `fix` for a fix). One testable requirement per row: if you cannot
   say how it is accepted, it is not a requirement yet. `check` refuses sign-off while a row is
   `proposed` (C22).
4. **Won't-have, populated** (C8 fails while it is empty): what this build is not doing and
   where it goes instead: **a later iteration of this build** (back in only by amendment),
   **someone else's system**, or **Dropped**. Never "a later build": `check` refuses a
   destination naming a build. Read this list aloud at the gate; it is the part people skip.
5. **Iteration plan.** Which requirements each planned iteration takes, ordered so each leaves
   the developer something to run and judge, riskiest unknown first. It is not signed off and
   changes freely; each iteration's `takes:` is the record. If the whole scope fits one
   iteration, carry on with one (a build is never demoted) and recommend lite next time.
6. **Decisions taken in this phase**, so design does not reopen them.
7. **Research for the first design**: what to investigate and what each would settle. "Whether
   the payment provider can refund part of an order", not "refunds".

**Adopted builds.** When old flat builds will be adopted ([publish.md](publish.md#adopted-builds)),
each requirement one already met cites it as `<id>/<requirement>`
(`ST261021.teacher-dashboard.01/M3`); coverage counts that build's review.

If everything is a Must, the scope has not been prioritised: say what that does to the build and
offer to move some to a later iteration or Won't-have.

## Amendments

After the sign-off a requirement is added or changed by **amendment**, never by reopening the
scope: rewrite the row in place with "(amended YYYY-MM-DD)", set Agreed back to `proposed`, put
the old wording and the reason in the edit log, and ask the developer to re-agree it; the next
sign-off waits until they do. `europa phase 1-scope --reopen` is only for changing the framing,
its problems and outcomes, and pauses the iteration in progress.

## Lite builds

The same conversation, a shorter document:

- **No Outcomes and no Iteration plan.** The Problem section carries why now.
- **Rows have three cells**: id, requirement, accepted by. No *Agreed*: the developer agrees the
  requirements **as a whole** at sign-off (no C22). Put every row to them all the same.
- **A changed requirement** after sign-off is rewritten, with a dated edit-log line naming the
  change and the developer's yes.
- **Won't-have goes to someone else's system, or Dropped** (C8 refuses a later iteration). If
  the work needs one, recommend `europa promote`, now or in design.
- Aim for under 150 lines ([../reference/lite.md](../reference/lite.md#length)).

## The gate

Put the scope to the developer: problems, outcomes, every MoSCoW row, **the Won't-have list
read aloud**, and the suggested iteration plan. In a build of iterations, remind them that
every iteration audits the code it changes against the design patterns and the code standards,
and builds to them ([audit.md](../actions/audit.md#in-a-build)): better code, but more time and
tokens in every design, code and review. If they opt out, set `standards: off` in `0-build.md`
and say so in its *what changed* list. Then [sign-off](../actions/signoff.md). In a lite build
they agree the requirements as a whole. Do not begin design until they have.
