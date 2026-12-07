---
name: pipeline-publish
description: Phase 5 of the pipeline workflow — deliver the reviewed build to its users, the way the project's brief says it delivers — a versioned alpha, beta or full distributable people install, or a deployment that goes live. Use once review is signed off, when a build's state file reads phase 5-publish, or when asked to package, publish, cut a version, make a distributable, go live, deploy to production or push live. Uses the project's own publish step (run by the agent, or done by hand by the developer when the brief says manual), records the version, writes release notes, and proves the delivered build with an install test or a live check. Completes the build and tags it.
model: sonnet
---

# Phase 5 — Publish

**Load the `pipeline` skill first if you have not.** Review must be signed off.

Publishing is how the build reaches its users. What that means is a project fact, not a skill
fact:

```
~/.claude/skills/pipeline/scripts/pipeline project delivery
```

| `delivery` | Publishing means | Proved by |
|---|---|---|
| **`distribute`** | Packaging something people install: an archive, an installer, a package. Putting it in front of the public is the developer's act, outside the workflow | An **install test** |
| **`deploy`** | Putting the build live on the service its users reach | A **live check** |
| **`none`** | Nothing to deliver yet | — |

A dash in the brief with a publish command recorded means `distribute`, as before. If the brief
records neither and the project could deliver, ask the developer which it is and record
`delivery` in `docs/project.md`.

A fresh session reads the state file, `4-review.md`'s *Requirements met* and *Next steps*, and
`docs/development/VERSIONS.md`. Release notes draw on the acceptance tables of the builds the
version includes.

## Who runs the publish step

```
~/.claude/skills/pipeline/scripts/pipeline project publish
```

- **A command** — run it. Never invent one.
- **`manual: …`** — the developer does it, by hand, and no one else: the agent may have no way to
  reach the place it goes, and must not try. Prepare everything the developer needs, wait for
  them to say it is done, then verify.
- **Nothing recorded, and the project could deliver** — ask the developer what publishing means
  here and who does it, and record it in `docs/project.md`: a command, or `manual: <who does
  what>`.
- **Nothing to deliver yet** — packaging or going live is a later build, say. Record that in
  `5-publish.md` with the reason and the build that will change it, record `version: none`, and
  go to the gate.

## Version it

Design planned the version; it is already in the state file. Confirm it against what was
actually built, using the scheme in `docs/development/VERSIONS.md`. If the scope moved enough to
change it, propose the revision with the reason, and record it in the Version table's "Planned at
design" row and the edit log once the developer agrees. A number already tagged is never reused;
`check` refuses it. Fetch tags first (`git fetch --tags`) when teammates publish too: `check` sees
only the tags this clone has.

### Distribute: builds, versions and stages

A build is a unit of work; a version is what users install, and one version can contain several
builds. Each version has a stage:

| Stage | Means | Public? |
|---|---|---|
| **alpha** | For developer testing. In progress; more builds are required | No |
| **beta** | For public or third-party testing. Mostly feature complete; one or two builds may remain | For testing |
| **full** | The public, final release of a major version. Feature complete; always `X.0.0` | Yes |

**The stage is judged against the project, not the build**: against the list of what *full*
means — the project's roadmap or agreed scope. Read it, propose the stage with the reason, and let
the developer choose.

### Deploy: usually no version

A deployed service has no stage, and usually no version users see: `version: none`, unless the
project's scheme in `VERSIONS.md` names one (a date, a release number). The record of what went
live is the commit.

## Distribute: build it, then install it as a user would

Run the publish command. Record what was produced, where, and its checksum, under **What was
delivered**, with `pipeline evidence` so the output is quoted rather than remembered.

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
what changed, what is known not to work. Draw them from the builds included — their acceptance
tables and known issues. For a deployed service they are change notes for its users and the
people who support them.

Every requirement `4-review.md` owes to publish gets a **Delivery test** row naming its id, with
a real result. `check` refuses the sign-off without it (C25).

Record under **Rolling back** how to take it back if it proves wrong: withdraw the version, or
redeploy the previous commit and undo any data step.

## The gate, and the tags

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Run `pipeline suggest` and give the developer the commit, set `status: awaiting-signoff`, and put the version, release notes
and delivery test results to the developer. When they sign off, `pipeline signoff` completes the
build and tags `build/<id>.<slug>`, plus `v<version>` when a version was recorded. Tell the
developer both tags and the push command it printed. Run `pipeline suggest` again for the state file it rewrites.
