---
name: pipeline-init
description: The initial build — set a project up from nothing so pipeline can run in it, then scope the first build. Use when a developer brings an idea with no project behind it yet, when a repository is empty or has no docs/, when asked to "start a new project", "set this up", "begin from scratch", or when pipeline status reports no builds in a repo that has never used it. Establishes the repository, writes the project brief, offers the sign-off gate, and chooses the smallest first build. Use before pipeline-requirements on a project's first build.
---

# The initial build

Everything pipeline needs in order to run, and the one decision a new project is most likely to get
wrong: how big the first build should be.

**Load the `pipeline` skill first if you have not.** Then:

```
~/.claude/skills/pipeline/scripts/pipeline status
```

If that reports builds, this is not an initial build — go to `pipeline` and resume. If it reports
none, work through the five steps below **in order**, and stop at each question.

## 1. Establish the ground

Pipeline is repo-scoped, because sign-off tags builds and `check` is meant to run in CI.

- **Not a git repository?** Say so and ask before running `git init`. Creating a repository in a
  directory the developer did not mean is annoying to undo.
- **Already a repository?** Read it, even if it looks empty. A `.gitignore`, a stray script, a
  `package.json`, one commit message — all of it is signal about what this is meant to become.

**Read before you write** applies to a near-empty project too. Ask what exists elsewhere: a
prototype in another folder, notes, a spreadsheet, an earlier attempt that failed. Those are the
project's real starting documentation and they are usually not in the repo.

## 2. Write the project brief

`docs/project.md` — the file every later build reads its facts from. Use `pipeline-docs project`
for the mechanics; what matters here is the conversation:

- **What is this project, in a paragraph?** In the developer's words, not yours.
- **Who is it for, and who runs it?** The answer shapes every later interface decision.
- **Ground rules.** What must never be touched, what must keep working, what is off limits.
- **Where does documentation live?** Decide now, link to it, and do not duplicate it later.
- **How does a change reach its users, and who does it?** A package people install
  (`distribute`), a service someone puts live (`deploy`), or nothing yet. Ask who runs each step:
  a step only the developer can do — a production deploy the agent cannot reach — is recorded as
  `manual: <who does what>`.
- **Is this a team?** If others work in the repository: the branch that goes live (`main`), how
  branches reach it (`merge`), and the team's commit convention (`commits`). Read `git log` and
  the branch list first and propose what you see.

**Leave the fact table honest.** `stack`, `test`, `build`, `deploy` are mostly dashes at this
point in a new project, and a dash is correct. **Do not guess a stack here** — that is a design
decision, taken in phase 2 with the developer, and writing it down now makes it look settled
when it is not.

`check` verifies that every recorded command resolves, so an aspirational entry becomes a failing
build. Record what is true today.

**On a team, the brief reaches the main branch before anyone starts a build.** `pipeline new`
scaffolds a brief where there is none, so two developers starting builds on separate branches
each write one, and the merge conflicts. The developer commits the brief, and has it merged, first.

## 3. Offer the gate

Once per machine, not once per project — and on a team, once on each developer's machine:

```
~/.claude/skills/pipeline/scripts/pipeline hook --status
```

If it is not installed, **offer it and explain what it does** before running
`pipeline hook --install`. It is a `Stop` hook that refuses to let a turn end with a phase gate
crossed or the bookkeeping adrift. It exits silently in any repository with no builds, blocks only
on bookkeeping and gates, and `PIPELINE_GATE=off` releases it.

It affects every session on the machine, so it is the developer's call, not yours.

## 4. Choose the smallest first build

The hardest and most valuable step. A new project arrives as a whole idea, and the instinct is to
make the first build the whole idea. Resist it.

**The first build is the thinnest feature that proves the idea is worth continuing.** Something
that runs, that a person can see working, end to end — not a layer, not scaffolding, not "the
data model".

Then name the rest. Walk the developer through the idea and split it:

- What goes in the first build
- What becomes the second, third, fourth — named, in the order they unblock each other
- What is not happening at all

Everything outside the first build goes into its **Won't-have list with a destination**. On a
new project that list is long, and that is a sign the split is honest rather than a sign of
trouble.

Ask them directly: *if only one of these worked by the end of the week, which one?* The answer is
usually the first build.

## 5. Open the first build

Ask about size first — `small` for something genuinely minor, `standard` for anything with a
design worth writing down. A project's first build is almost always `standard`.

```
~/.claude/skills/pipeline/scripts/pipeline new <slug> --title "…"
```

It allocates the build's id from the developer's initials, today's date and the branch, and
records them as its owner.

Then hand over to **`pipeline-requirements`**, which takes the scope conversation from here.

## What not to do yet

These are the four ways a new project goes wrong in the first hour:

- **Do not scaffold a stack.** No `npm create`, no `dotnet new`, no cookiecutter. Installing a
  boilerplate chooses the architecture before anyone has agreed the requirements. That happens in
  phase 3, after design, and `pipeline-develop` owns it.
- **Do not write code.** Not even "just to try it". A prototype that exists becomes the design by
  default.
- **Do not pick a framework, database or hosting platform.** Phase 2, with the developer.
- **Do not fill the brief with intentions.** A brief that records what you hope will be true is
  the stale brief the validator exists to catch.

What you *should* do straight away is ask questions. A new project is the point of maximum leverage
for the developer's own thinking, and the cheapest moment to change direction.
