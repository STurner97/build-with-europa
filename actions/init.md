# Init: a project europa has never seen

For an idea with no project behind it, an empty repository or one with no `docs/`, "start a new
project", or `europa status` reporting no builds in a repository that has never used europa. If
`status` reports builds, this is not init: resume. Otherwise work through the steps in order,
stopping at each question.

## 1. The ground

- **Not a git repository?** Ask before `git init`.
- **Already one?** Read it, even if it looks empty: a `.gitignore`, a script, one commit message
  all say what it is meant to become. Ask what exists elsewhere: a prototype, notes, an earlier
  attempt. That is the real starting documentation.

## 2. The project brief

`docs/project.md` (mechanics: [docs.md](docs.md#europa-docs-project)). The conversation:

- What is this project, in the developer's words? What is it meant to become? (That prose is
  where ideas beyond the first build live.) Who is it for, and who runs it?
- Ground rules: what must never be touched or must keep working.
- Where documentation lives.
- How a change reaches users (`distribute`, `deploy` or nothing yet) and **who does each step**:
  one only the developer can do is `manual: <who does what>`.
- Is it a team? Then `main`, `merge` and `commits`: read `git log` and the branches and propose
  what you see.

**The fact table records only what is true today.** `stack`, `test`, `build`, `deploy` are
mostly dashes in a new project, and that is right; `check` fails a recorded command that does not
resolve. **Do not guess a stack**: that is the first design's decision, with the developer.

On a team, the developer commits and merges the brief before anyone starts a build: `europa new`
writes one where there is none, and two branches doing that conflict.

## 3. Offer the gate

`europa hook --status`. If it is not installed, explain it before offering `hook --install`: a
`Stop` hook that refuses to end a turn with a gate crossed or the bookkeeping adrift, silent in
repositories with no builds. It affects every session on the machine (each developer installs
their own), so it is the developer's call. A blocked turn is released by fixing what it reports,
never by switching it off.

## 4. Choose the first build

The instinct is to make the first build the whole idea. Resist it. **The first build is the
smallest thing worth putting in front of its users**, running end to end, not a layer or
scaffolding; its first iteration is the thinnest feature that proves the idea is worth
continuing. Walk the developer through what the first build delivers, how it splits into
iterations (riskiest first), and what it is not doing: that goes into its Won't-have list, and
the ideas for afterwards stay in the brief's prose. A long Won't-have list on a new project means
the split is honest. Ask: *if only one of these worked by the end of the week, which one?*

## 5. Open it

`europa new <slug> --title "…"` (with `--lite` if that is the developer's choice), then
[../phases/scope.md](../phases/scope.md).

## Not yet

- **No scaffolding** (`npm create`, `dotnet new`): a boilerplate chooses the architecture before
  the scope is agreed. That happens in the first iteration's code phase.
- **No code**, not even to try it: a prototype becomes the design by default.
- **No framework, database or hosting choice**: that is design, with the developer.
- **No intentions in the fact table**: a brief recording hopes is the stale brief `check` exists
  to catch.

Ask questions instead: a new project is the cheapest moment to change direction.
