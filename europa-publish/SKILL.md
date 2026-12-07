---
name: europa-publish
description: Phase 5 of the europa workflow — deliver the reviewed build to its users, the way the project's brief says it delivers — a distributable people install, or a deployment that goes live. Use once review is signed off, when a build's state file reads phase 5-publish, or when asked to package, publish, make a distributable, go live, deploy to production or push live. Uses the project's own publish step (run by the agent, or done by hand by the developer when the brief says manual), writes release notes, and proves the delivered build with an install test or a live check. Completes the build and tags it.
model: sonnet
---

# Phase 5 — Publish

**Load the `europa` skill first if you have not.** Review must be signed off.

Publishing is how the build reaches its users. What that means is a project fact, not a skill
fact:

```
~/.claude/skills/europa/scripts/europa project delivery
```

| `delivery` | Publishing means | Proved by |
|---|---|---|
| **`distribute`** | Packaging something people install: an archive, an installer, a package. Putting it in front of the public is the developer's act, outside the workflow | An **install test** |
| **`deploy`** | Putting the build live on the service its users reach | A **live check** |
| **`none`** | Nothing to deliver yet | — |

A dash in the brief with a publish command recorded means `distribute`, as before. If the brief
records neither and the project could deliver, ask the developer which it is and record
`delivery` in `docs/project.md`.

A fresh session reads the state file and `4-review.md`'s *Requirements met* and *Next steps* —
for a build made of iterations, every iteration's. Release notes draw on their acceptance tables.

There are no versions (they were removed): a build goes out as itself and is tagged
`build/<name>`. An old build's `version:` line is read and ignored.

## Who runs the publish step

```
~/.claude/skills/europa/scripts/europa project publish
```

- **A command** — run it. Never invent one.
- **`manual: …`** — the developer does it, by hand, and no one else: the agent may have no way to
  reach the place it goes, and must not try. Prepare everything the developer needs, wait for
  them to say it is done, then verify.
- **Nothing recorded, and the project could deliver** — ask the developer what publishing means
  here and who does it, and record it in `docs/project.md`: a command, or `manual: <who does
  what>`.
- **Nothing to deliver yet** — packaging or going live is a later build, say. Record that in
  `5-publish.md` with the reason, and go to the gate.

## Distribute: build it, then install it as a user would

Run the publish command. Record what was produced, where, and its checksum, under **What was
delivered**, with `europa evidence` so the output is quoted rather than remembered.

Then the **install test**, under **Delivery test**: the developer installs the distributable
fresh, the way a user would, **following its install notes**, and runs it. You drive everything
you can; they do what needs a person. A distributable that only works from the source tree has
not been published.

- A shortcut — a deploy script instead of the notes, an install over a previous one instead of a
  clean one — is not the user's path. Use one only with the developer's agreement, and record
  the row as `Pass with a limit`, saying what was not exercised.

## Deploy: go live, then check it live

1. **Merged first.** When the brief records a `main` branch, the build goes live from it: confirm
   the build's branch is merged by the team's own process before anything else. Tags belong on
   the commit that went live.
2. **The go-live checklist.** Write it for whoever does the step: the commit going live, any
   configuration to change, any data or schema step and the order it runs in, and the rollback
   for each. A data step needs its own way back.
3. **Go live.** Run the publish command — or, for `manual:`, hand the developer the checklist and
   stop until they say it is done. Never deploy around them.
4. **The live check**, under **Delivery test**: the build as its users reach it, on the live
   service. Drive what you can reach; for what you cannot, tell the developer exactly what to do
   and what to look for, and record what they saw.
5. **Record what went live**, under **What was delivered**: the commit, the environment, when,
   and who put it there.

## Release notes, and the way back

Write **release notes** for the people who use it, not for developers: what they can do now,
what changed, what is known not to work. Draw them from what the build delivered — its acceptance
tables and known issues. For a deployed service they are change notes for its users and the
people who support them.

Every requirement `4-review.md` owes to publish gets a **Delivery test** row naming its id, with
a real result. `check` refuses the sign-off without it (C25).

Record under **Rolling back** how to take it back if it proves wrong: withdraw the distributable,
or redeploy the previous commit and undo any data step.

## The gate, and the tags

```
~/.claude/skills/europa/scripts/europa check
```

Run `europa suggest` and give the developer the commit, set `status: awaiting-signoff`, and put the release notes
and delivery test results to the developer. When they sign off, `europa signoff` completes the
build and tags it `build/<name>`. Tell the
developer the tag and the push command it printed. Run `europa suggest` again for the state file it rewrites.
