---
name: pipeline-docs
description: Maintain a project's documentation for the pipeline workflow — the project brief that pipeline reads its facts from, a build's or version's state file, binding decisions, and the generated navigation. Use when starting work in a repository pipeline has not seen, when asked to write up or update project docs, when a test/build/deploy command changes, when a decision needs recording so future work honours it, or when a state file has drifted from reality. Takes a target: project, build, decision, or index.
---

# pipeline-docs `<target>`

The project's documentation is where pipeline learns the project's facts, so keeping it true is not
housekeeping — it is what makes the next build cheaper than this one.

**Load the `pipeline` skill first if you have not.**

| Target | Use it when |
|---|---|
| `project` | Starting in a new repository, or a command, how a change reaches users, or a team convention changed |
| `build` | A state file (`0-build.md` or `version.md`) has drifted from what is actually true |
| `decision` | Something was decided that must bind future work |
| `index` | Navigation or a version's builds list looks stale |

## `pipeline-docs project`

Creates or refreshes `docs/project.md` — the brief. This is the seam between a workflow that knows
no projects and a project that knows no workflow.

**Read before you write.** Go through whatever documentation already exists — `README`, `docs/`,
`CONTRIBUTING`, `Makefile`, `package.json` scripts — and propose the brief from what you found.
Then confirm **each fact with the developer**; do not record an inferred command as though it were
established. Inference is guesswork in exactly the projects that are unusual.

**Link, do not duplicate.** A project with good documentation gets a thin brief that points at it.
A project with none gets its first document. Never copy a paragraph that already exists somewhere
the developer maintains.

The fact table is read by `pipeline project <fact>`, so keep its row names and shape. Two
projects, to show the range — a command-line tool people install, and a web application a team
deploys by hand:

```markdown
| Fact | Value |
|---|---|
| stack | Python 3 CLI, SQLite |
| test | make test |
| build | make build |
| lint | make lint |
| delivery | distribute |
| deploy | — |
| publish | make dist |
| main | — |
| merge | — |
| commits | — |
| docs | [docs/](./) — read decisions-and-next-steps first |
```

```markdown
| Fact | Value |
|---|---|
| stack | ASP.NET MVC, SQL Server |
| test | dotnet test |
| build | dotnet build |
| lint | — |
| delivery | deploy |
| deploy | manual: the developer publishes to the staging server |
| publish | manual: the developer publishes to the live server |
| main | master |
| merge | merge |
| commits | `<Project> - <Area> - <what changed>` |
| docs | [README.md](../README.md) |
```

| Fact | Records |
|---|---|
| `delivery` | How a change reaches users: `distribute` (a package people install), `deploy` (a service someone puts live), or `none` yet |
| `deploy` | How a build reaches a test or staging environment, for review |
| `publish` | How a version is put live (or packaged), and who does it |
| `main` | The branch versions merge into to go live; the live tag is read from it |
| `merge` | `merge`, `squash` or `rebase` — how an approved version reaches `main` |
| `commits` | The team's commit convention, replacing caveman |

A dash means the project genuinely has none. A step only a person can do is written
`manual: <who does what>`: the agent prepares it and verifies it, and `check` does not look for
it on the machine. `check` verifies that every other recorded command still resolves, so **a
stale brief fails the build** — which is deliberate, because a stale brief is worse than no
brief. Ask who does each step, not just what it is: on a team, the answer to "can the agent
deploy this?" is often no.

Everything around the table is prose for people: what the project is, its ground rules, what must
not be touched.

## `pipeline-docs build`

Bring a state file back in line with reality. Read the build's documents and the code, then
correct the front matter — `phase`, `status`, `signed_off`, `blocked_on` — and the body's *what
changed during the build* and *open questions*.

Make `next` a real next action, in one sentence, naming who does what.

Then `pipeline check`, and `pipeline index` to refresh navigation.

Never improve a state file by deleting the awkward parts. An unresolved question recorded is worth
more than a tidy document.

## `pipeline-docs decision`

Record a decision so later work honours it. It goes in the project's own documentation — not in a
build document, which describes one build and will be read as history.

Write what was decided, **why**, what was rejected, and the date. Then say in the build's state
file that it was recorded and where.

**A recorded decision is binding until the developer changes it.** When a later build contradicts
one, that build must say so openly and the developer must change the decision — not work around
it quietly.

## `pipeline-docs index`

```
~/.claude/skills/pipeline/scripts/pipeline index
```

Regenerates every navigation header and each version's *Builds* list from the state files. Only
fenced generated regions are rewritten; prose is never touched. There is no project-wide index
file: one regenerated on every branch conflicts on every merge, and `pipeline status` (with
`--all` for every branch) answers the same question live.

## Writing style, everywhere

Hard wrap at 95 columns, breaking at clause boundaries — review happens in diffs, and a reflowed
paragraph is an unreviewable diff. Delete template prompts once you have answered them. Never
leave `TODO` or `TBD` in anything heading for sign-off.
