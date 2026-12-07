# Docs: `/europa docs <target>`

The project's documentation is where europa learns the project's facts, so keeping it true is
what makes the next build cheaper.

| Target | When |
|---|---|
| `project` | A new repository, or a command, delivery route or team convention changed |
| `build` | A state file has drifted from what is true |
| `decision` | Something was decided that must bind future work |
| `index` | The development index or navigation looks stale |

## `/europa docs project`

Creates or refreshes `docs/project.md`, the brief. Read what exists first (README, `docs/`,
CONTRIBUTING, Makefile, `package.json` scripts) and propose the brief from it, then **confirm
each fact with the developer**: an inferred command recorded as fact is a guess. Link to
documentation that exists; never copy it.

`europa project <fact>` reads the fact table, so keep its row names and shape:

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
| `delivery` | `distribute` (a package people install), `deploy` (a service someone puts live), or `none` |
| `deploy` | How work reaches a test or staging environment, for review |
| `publish` | How a build is packaged, or put live |
| `main` | The branch that goes live |
| `merge` | `merge`, `squash` or `rebase`: how a branch reaches `main` |
| `commits` | The team's commit convention |

A dash means the project has none. A step only a person can do is `manual: <who does what>`.
`check` verifies every other recorded command resolves, so a stale brief fails the build, on
purpose. Ask **who** does each step, not just what it is: on a team, the agent often cannot
deploy. Around the table, prose for people: what the project is and is meant to become, its
ground rules, what must not be touched.

## `/europa docs build`

Bring `0-build.md` or `0-iteration.md` back in line with the documents and the code: `phase`,
`status`, `signed_off`, `blocked_on`, the build's `iteration:` or the iteration's `takes:`, and
the body's *what changed* and *open questions*. Make `next` one real action naming who does
what. Then `europa check` and `europa index`. Never tidy a state file by deleting the awkward
parts: an unresolved question recorded is worth more.

## `/europa docs decision`

Record it in the project's own documentation, not a build document, which will be read as
history: what was decided, **why**, what was rejected, and the date. Note in the build's state
file where it was recorded. A recorded decision binds until the developer changes it; later work
that contradicts one says so openly.

## `/europa docs index`

`europa index` regenerates `docs/development/README.md` and every navigation header from the
state files, rewriting only the fenced generated regions. `new`, `iteration new`, `phase` and
`signoff` already run it; use it after editing a state file by hand.
