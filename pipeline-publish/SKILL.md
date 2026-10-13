---
name: pipeline-publish
description: Phase 5 of the pipeline workflow — turn the reviewed build into a distributable a user can install, as a versioned alpha, beta or full release. Use once review is signed off, when a build's state file reads phase 5-publish, or when asked to package, publish, cut a version, or make a distributable. Builds it with the project's own publish command, records the version and stage, writes release notes, and has the developer install-test it. Completes the build and tags it.
model: sonnet
---

# Phase 5 — Publish

**Load the `pipeline` skill first if you have not.** Review must be signed off.

Publishing turns the source into something a user can install. **Releasing it** — uploading it,
announcing it, putting it in front of the public — is the developer's act, outside the workflow.

A fresh session reads the state file, `4-review.md`'s *Requirements met* and *Next steps*, and
`docs/development/VERSIONS.md`. Release notes draw on the acceptance tables of the builds the
version includes.

## Builds and versions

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

## Has this project got anything to publish yet?

```
~/.claude/skills/pipeline/scripts/pipeline project publish
```

- **The brief records a publish command** — use it. Never invent one.
- **It records none, and the project could publish** — ask the developer what publishing means
  here (an archive, an installer, a package), and record the command in `docs/project.md`.
- **There is nothing installable yet** — packaging is a later build, say. Record that in
  `5-publish.md` with the reason and the build that will change it, record `version: none`, and
  go to the gate.

## Version it

Design planned the version and stage; they are already in the state file. Confirm them against
what was actually built, using the scheme in `docs/development/VERSIONS.md`. If the scope moved
enough to change the number or the stage, propose the revision with the reason, and record it in
the Version table's "Planned at design" row and the edit log once the developer agrees. A number
already tagged is never reused; `check` refuses it.

## Build the distributable, then test it as a user would

Run the publish command. Record what was produced, where, and its checksum, with
`pipeline evidence` so the output is quoted rather than remembered.

Write **release notes** for the people who will install it, not for developers: what they can do
now, what changed, what is known not to work. Draw them from the builds included — their
acceptance tables and known issues.

Then the **install test**: the developer installs the distributable fresh, the way a user would,
**following its install notes**, and runs it. You drive everything you can; they do what needs a
person. Record real results. A distributable that only works from the source tree has not been
published.

- A shortcut — a deploy script instead of the notes, an install over a previous one instead of a
  clean one — is not the user's path. Use one only with the developer's agreement, and record
  the row as `Pass with a limit`, saying what was not exercised.
- Every requirement `4-review.md` owes to publish gets a row naming its id, with a real result.
  `check` refuses the sign-off without it (C25).

Record **how to withdraw it** if it proves wrong.

## The gate, and the tags

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Commit (per `pipeline-git`), set `status: awaiting-signoff`, and put the version, stage, release
notes and install results to the developer. When they sign off, `pipeline signoff` completes the
build and tags `build/<NN>-<slug>`, plus `v<version>` when a version was recorded. Tell the
developer both tags. Commit the state file it rewrites.
