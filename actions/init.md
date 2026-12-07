# Init — the initial build

Set a project up from nothing so europa can run in it, then scope its first build. For when a
developer brings an idea with no project behind it yet, when a repository is empty or has no
`docs/`, when asked to "start a new project", "set this up" or "begin from scratch", or when
`europa status` reports no builds in a repo that has never used europa. It covers everything
europa needs in order to run, and the one decision a new project is most likely to get wrong: how
big the first build should be.

```
~/.claude/skills/europa/scripts/europa status
```

If that reports builds, this is not an initial build — go back to the router and resume. If it
reports none, work through the five steps below **in order**, and stop at each question.

## 1. Establish the ground

Europa is repo-scoped, because sign-off tags builds and `check` is meant to run in CI.

- **Not a git repository?** Say so and ask before running `git init`. Creating a repository in a
  directory the developer did not mean is annoying to undo.
- **Already a repository?** Read it, even if it looks empty. A `.gitignore`, a stray script, a
  `package.json`, one commit message — all of it is signal about what this is meant to become.

**Read before you write** applies to a near-empty project too. Ask what exists elsewhere: a
prototype in another folder, notes, a spreadsheet, an earlier attempt that failed. Those are the
project's real starting documentation and they are usually not in the repo.

## 2. Write the project brief

`docs/project.md` — the file every build reads its facts from. The mechanics are in
[docs.md](docs.md) (*project*); what matters here is the conversation:

- **What is this project, in a paragraph?** In the developer's words, not yours.
- **What is it meant to become?** The whole idea, in prose. This is where the ideas beyond the
  first build live — not in the first build's scope.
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
decision, taken with the developer in the first iteration's design, and writing it down now makes
it look settled when it is not.

`check` verifies that every recorded command resolves, so an aspirational entry becomes a failing
build. Record what is true today.

**On a team, the brief reaches the main branch before anyone starts a build.** `europa new`
scaffolds a brief where there is none, so two developers starting builds on separate branches
each write one, and the merge conflicts. The developer commits the brief, and has it merged, first.

## 3. Offer the gate

Once per machine, not once per project — and on a team, once on each developer's machine:

```
~/.claude/skills/europa/scripts/europa hook --status
```

If it is not installed, **offer it and explain what it does** before running
`europa hook --install`. It is a `Stop` hook that refuses to let a turn end with a phase gate
crossed or the bookkeeping adrift. It exits silently in any repository with no builds, and blocks
only on bookkeeping and gates. It is intended behaviour, and a blocked turn is released by fixing
what it reports, never by switching it off.

It affects every session on the machine, so it is the developer's call, not yours.

## 4. Choose the first build

The hardest and most valuable step. A new project arrives as a whole idea, and the instinct is to
make the first build the whole idea. Resist it.

**The first build is the smallest thing worth putting in front of its users** — something that
runs, that a person can see working, end to end; not a layer, not scaffolding, not "the data
model". Inside it, **the first iteration is the thinnest feature that proves the idea is worth
continuing.**

Walk the developer through the idea and split it:

- What the first build delivers — its problems and outcomes
- How that splits into iterations, in the order they unblock each other, riskiest first
- What the first build is not doing

What the first build is not doing goes into its **Won't-have list** — Dropped from this build,
someone else's system, or a later iteration if it may come back in. The ideas for after it stay in
the brief's *what it is meant to become*. No build decides the scope of the next: each is scoped
when it starts, from what is known then. On a new project the Won't-have list is long, and that
is a sign the split is honest rather than a sign of trouble.

Ask them directly: *if only one of these worked by the end of the week, which one?* The answer is
usually the first iteration.

## 5. Open the first build

```
~/.claude/skills/europa/scripts/europa new <slug> --title "…"
```

It names the build's folder from today's date, the branch and the slug, and records the developer
as its owner. Then read [../phases/scope.md](../phases/scope.md), which takes the scope
conversation from here.

## What not to do yet

These are the four ways a new project goes wrong in the first hour:

- **Do not scaffold a stack.** No `npm create`, no `dotnet new`, no cookiecutter. Installing a
  boilerplate chooses the architecture before anyone has agreed the scope. That happens in the
  first iteration's code phase, after its design.
- **Do not write code.** Not even "just to try it". A prototype that exists becomes the design by
  default.
- **Do not pick a framework, database or hosting platform.** That is design, with the developer.
- **Do not fill the brief with intentions.** A brief that records what you hope will be true is
  the stale brief the validator exists to catch. (What the project is *meant to become* is
  prose, and says so; the fact table records only what is true.)

What you *should* do straight away is ask questions. A new project is the point of maximum leverage
for the developer's own thinking, and the cheapest moment to change direction.
