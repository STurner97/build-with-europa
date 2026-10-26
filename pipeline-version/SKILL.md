---
name: pipeline-version
description: Start a version on a branch — the body of new features that will go live together — before any build. Use when a branch has no version in progress, when the developer starts work on a new branch, says "new version", "start the next version", "let's begin X" in a project that uses pipeline, or asks to rename a version. The developer names it and chooses standard (several builds) or small (one quick change); the agent advises. Then hands over to pipeline-requirements, or pipeline-small.
model: sonnet
---

# Start a version

**Load the `pipeline` skill first if you have not.** Then `pipeline status`.

A version belongs to the branch it is started on. A branch holds **one version in progress** at a
time; an approved version waiting to go live may sit beside it. If `status` shows one already in
progress here, carry on with it instead.

## Ask the developer two things

**1. Its name.** Lowercase words joined by hyphens. Suggest the branch name: the scope is not known
yet, so the work is the best name there is. The developer can rename it until it is live
(`pipeline version rename <new>`), and should when the scope settles into something clearer.
Names must be free on every branch and tag; `version new` checks.

**2. Its type.** Explain and recommend, then let them choose:

| Type | For | Costs |
|---|---|---|
| **Standard** | A body of features: several builds, each scoped, designed, built, reviewed | Sessions on Opus for judgement, Sonnet for building |
| **Small** | One bounded change: requirements, development and go-live in one file and one session, one sign-off | One Sonnet session |
| **None** | Not code for users: an investigation, a hand-run script, a hotfix, a skill | Nothing: no version, just do the work |

Recommend small when the change fits in a sentence and needs no design worth writing down.

## Create it

```
~/.claude/skills/pipeline/scripts/pipeline version new <name> [--small]
```

Link the `version.md` it created. Fill in *What this version is* with the developer, in their
words, in one paragraph. Leave *Scope* as it is unless they already know features; the first
build's requirements fill it.

Then hand over: standard → `/pipeline-requirements` on Opus, in a fresh session. Small → carry on
with `/pipeline-small` here.
