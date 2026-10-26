---
name: pipeline
description: The development workflow router for building software in phased builds (requirements → design → development → review → publish) — load this FIRST for any multi-phase build work, before any other pipeline-* skill. Not for CI/CD or data pipelines. Use when starting, resuming, or putting down a piece of work: "let's build X", "I have an idea for", "what's next", "where were we", "pick up where we left off", "continue the build", "resume", or any mention of a build id, a phase (requirements, design, development, review, publish), a MoSCoW list, an acceptance, a version, or a sign-off. Also use unprompted in any repository containing docs/development/, and whenever a request implies a feature large enough to need scoping before coding.
---

# Pipeline

A build is put-downable: any phase can be stopped and picked up later, by anyone, without losing
context. Three things make that true rather than aspirational — a state file that is always
current, a gate the developer passes at every phase, and a validator that notices when the
documents stop matching the work.

## Do this first, always

```
~/.claude/skills/pipeline/scripts/pipeline status
```

That answers the resume question in one call: what build, what phase, what is blocked, what is
next. **Then read the state file of the build you are working on, before any other file in it.**
Never infer where a build stands from the code or from conversation history.

If the repo has no builds **and has never used pipeline** — no `docs/project.md`, little or no
documentation, maybe not even a repository yet — this is an initial build: go to `pipeline-init`.

If the project is already set up and the developer is describing something to build, go to
`pipeline-requirements`. If they are describing a one-line fix, do not open a build at all — see
*Scale the ceremony* below.

## Who does what

| Role | Who | Owns |
|---|---|---|
| **Developer** | The person on the team who owns the build — its `owner:` | Scope, priorities, design choices, acceptance, every sign-off of their build |
| **Agent** | Claude | Research, proposals, code, tests, running every check, keeping the documents true |

On a team several developers run builds at once, each on their own branch. A build belongs to
its owner: you work on, and ask sign-off from, the developer at the keyboard for their own builds,
and leave a teammate's build — merged in from their branch — to them.

The developer decides; you make deciding easy. Put choices to them as options with a
recommendation and the trade-off, then build what they chose. They do only what needs a person —
a judgement, an action in the running app, a look at a screen. Everything you can run, you run.

## What owns what

The rule the whole framework follows. Breaking it is how a cross-project workflow becomes a
project-specific one:

| Category | Example | Lives in |
|---|---|---|
| Process | Scaffold a build, advance a phase, validate, report status | **These skills** |
| Project facts | The stack, the test command, how a change reaches users and who does it, the team's branch and commit conventions, ground rules | **`docs/project.md`** |
| Judgement | Must or Should, is this design sound, what to research | **Developer and agent** |

Never put a test command, build command, deploy command or team convention in a skill. Read it
with `pipeline project <fact>`. If the brief does not record it, ask the developer and write it
there. A step only a person can do is recorded as `manual: <who does what>`: you prepare it and
verify it, and never try to do it yourself.

## Principles

**Write for people.** All code and documentation is human-readable and documented for future
development — people first, agents second.

**Explain the decisions.** At every gate, name the decisions that shaped the work, the reasoning,
and the alternative not taken, so the developer ends each phase understanding the build well
enough to change it.

**Evidence, not assertion.** Any claim about a system you do not control must quote the command
and output that prove it. Use `pipeline evidence <command>`; it captures the output verbatim,
including failures. Agents assert confidently and wrongly.

**Read before you write.** In an existing codebase, read its documentation and recorded decisions
before the first conversation. **A recorded decision is binding until the developer changes it.**
Never dismiss existing documentation as legacy.

**Scale the ceremony to the build.** A build is `small` — one state file, no phase documents —
or `standard`. The developer decides at `new` time and you ask rather than assume. Some work is
too small for a build at all; say so and just do it.

**Resist scope creep.** The Won't-have list is the only mechanism here that does this. A new idea
mid-build goes into the Won't-have list of the current build with a destination. It does not get
quietly built.

**Suggest, never assume.** A requirement is the developer's, agreed row by row. Where something
can be read two ways, write both readings and ask; an agent's reading, built and tested, is how
a developer loses data they meant to keep.

**Protect the developer's data and the session's environment.** A step that can delete or
overwrite the developer's real data runs on throwaway data, or after a backup, and you say so
before running it. Never cut the machine's network or move the directory the session runs in:
either ends the session. Test offline behaviour with the application's own tools instead.

## The phases

| # | Phase | Skill | Deliverable | Gate — the developer passes it, not you |
|---|---|---|---|---|
| 1 | `1-requirements` | `pipeline-requirements` | Agreed MoSCoW list, Won't-have included | Developer agrees the list |
| 2 | `2-design` | `pipeline-design` | Evidence-backed design and a **feature plan** | Developer approves, including any revised MoSCoW |
| 3 | `3-development` | `pipeline-develop` | **The accepted commit**, every Must with a real verdict | Developer accepts the build |
| 4 | `4-review` | `pipeline-review` | Every document true to the build, a **final acceptance test**, **next steps** | Developer passes the final acceptance |
| 5 | `5-publish` | `pipeline-publish` | The build delivered as the brief's `delivery` says — a distributable at a version and stage, or a deployment gone live, alone or with the other builds of its version — or "nothing to publish yet" | Developer install-tests or live-checks it; tags `build/<id>.<slug>`, and `v<version>` if there is one |

Development is cycled — tests, implement, acceptance with the developer, triage the feedback,
repeat — because running the thing finds what unit tests cannot, and those findings change the
code. Sign-off is **not a phase**. It is the gate on every phase, run with `pipeline-signoff`.

**Publishing is how a build reaches its users, and the brief says which way**
(`pipeline project delivery`). A project that **distributes** publishes a package; putting it in
front of the public is the developer's act, and the dispatcher refuses phase names containing
`release`. A project that **deploys** publishes by going live, with the project's own publish
step — often `manual:`, done by the developer, never by you.

Keep builds and versions apart. A **build** is a unit of work, and its phase 3 deliverable is an
*accepted commit*. For a project that distributes, a **version** is what users download and can
contain several builds; its stage is **alpha** (developer testing; more builds required, not
public), **beta** (public or third-party testing; mostly complete) or **full** (the public, final
release; a new major version). For a project that deploys, a version is the builds that go
live together: a build going live alone records `version: none`, and builds sharing one go-live
share a version, named for its work until it goes live and then renamed to the date. Never call
a build's accepted commit a beta.

**A finished build need not wait to go live before the next begins.** A build whose review
is signed off sets `status: awaiting-version` in publish and waits for the rest of its version;
the next build starts at once, and the commands that guess the build pass over the waiting one.
One go-live and one `pipeline signoff --version <v>` complete every member. Before any go-live,
alone (`pipeline check`) or shared (`pipeline version`), the **go-live precheck** confirms each
build going live is merged with its review signed off, and names every other unfinished build
already in the commit going live until it is taken out or acknowledged. See `pipeline-publish`.

Builds started under the earlier five-phase model (`3-implementation`, `4-testing`, `5-review`)
are migrated by hand; builds on an older template format move across with `pipeline format`:
see [reference/migration.md](reference/migration.md).

Versions are listed in `docs/development/VERSIONS.md`, generated by `pipeline index`, with the
project's version numbering scheme below its fence (the default is
[reference/versioning.md](reference/versioning.md)). Design plans the version; publish confirms
it.

## Models per phase

Judgement phases on Opus, building and packaging on Sonnet:

| Phase | Model |
|---|---|
| `1-requirements`, `2-design`, `4-review` | **opus** |
| `3-development`, `5-publish` | **sonnet** |

**One session per phase.** Decided 8 October 2026. A phase boundary is a session
boundary: the state file is built so a build can be put down and picked up with nothing lost, so
`pipeline status` and one file are all a fresh session needs. After a sign-off, the developer ends
the session and starts the next phase in a fresh one on its model —
`claude --model sonnet` for development and publish, `claude --model opus` otherwise. `pipeline
signoff` prints the exact command.

Within a session, `/model <name>` also switches durably; use it when a phase must continue in the
same session. You cannot switch the session yourself, so say when it is needed.

As a backstop, each phase skill pins its model in its frontmatter — but **only for the turn it
loads in**; Claude Code does not keep a skill's model for later turns. `pipeline phase` prints the
phase's model too.

**Starting a fresh session on a phase:** run `pipeline status`, read the build's state file, load
`pipeline` and the phase's skill, and carry on from `next`. Do not rely on anything from the
previous session that is not written down.

## Commits

**The agent never makes git commits** (decided 21 October 2026; to be revisited). Not for code,
documents, the state file or the index, and not for a rollback. The developer commits. When work
reaches a point that needs a commit, run `pipeline suggest`. It only reads git, and prints one
suggested commit per concern — the files, the `git add`, and a message in the repo's own style
(the brief's `commits` fact, else learned from recent history). Replace `<what changed>` with a
short, specific description in the same tense and casing as the examples it shows, then give the
developer the result. Never run the `git add` or `git commit` it prints. Do it at these points:
after the requirements and the design are written, at each green step in development, before
asking for any sign-off, and after a sign-off rewrites the state file. Do not wait for the
developer unless it is a gate. Every phase from development on is signed off against a commit,
so its sign-off refuses a dirty tree, and the refusal carries the same suggestion.

## Never cross a gate on your own

When a phase's work is done, **stop and ask**. Set `status: awaiting-signoff` and put the question
to the developer. Do not start the next phase because the current one looks finished.

The dispatcher enforces this — `pipeline phase` refuses to enter a phase whose predecessor is
unsigned — and a `Stop` hook refuses to let a turn end with the bookkeeping adrift. Both are
backstops. The gate is yours to respect.

## When scope changes mid-build

It will: acceptance testing is where the developer discovers what they actually want. Every change
goes one of two ways, and never into the code silently:

- **Deferred** — into the Won't-have list with a destination.
- **Requirement changed** — the row in `1-requirements.md` is amended in place, its Agreed cell
  goes back to `proposed`, and the edit log says what changed and why. The developer re-agrees
  it, and the cell takes the new date. A signed-off phase is not reopened for this; the amendment
  and the re-agreement are the record.

## When a build is abandoned

Sometimes the right outcome is to stop. Only the developer decides that. When they do, follow
**`pipeline-abandon`**: the build's documents are kept as the record of what was tried, its code
is rolled back with a new commit, never a rewrite, and the next idea is a new build.

## Documents describe the present

A phase document describes the build **as it is now**. When something changes, rewrite the
section; do not stack corrections under it, strike rows through, or renumber lists out of order.

History lives in one place per document: its **Edit log**, at the end — when the document changed
and what changed, one dated line each (`- **2026-10-08** — M4 narrowed to what is feasible`).
Every phase document has one, and `check` refuses a sign-off without a dated entry. The state
file's *what changed during the build* is the build-level history: one dated line per decision,
pointing at where the detail lives, never retelling it. A document that reads as a log is one
nobody reads.

**Record each fact once.** The same decision written into the state file, the requirement row,
the decisions list and the edit log is four things to keep true and four times the reading for
every session that follows. Write it where it belongs and link to it.

## The state file

`docs/development/<id>.<slug>/0-build.md`, where `<id>` is `<INITIALS><YYMMDD>.<BRANCH>.<NN>`
(for example `ST261019.recognition.01.recognition`). Read first, written continuously. Flat `key: value`
front matter, then prose for people. Full reference: [reference/state-file.md](reference/state-file.md).

A build's id is `<INITIALS><YYMMDD>.<BRANCH>.<NN>` — `ST261019.master.01.save-management` —
so two developers on two branches never take the same one, however they push. `pipeline new`
allocates it; **never write or guess an id**. Builds named `NN-slug` before this keep their names.

The one line that matters most is `next`. "Phase 2, in progress" tells a returning reader nothing.
"The developer reviews the M4 split" tells them where to put their hands. Keep it true.

Keep `blocked_on` honest too: if you are waiting on an answer, record the question as `O<n>` in
the state file's open questions and name it in `blocked_on`.

## The dispatcher

`~/.claude/skills/pipeline/scripts/pipeline` — bookkeeping only; it never writes content.
Full reference: [reference/dispatcher.md](reference/dispatcher.md).

| Command | Use |
|---|---|
| `status [build]` | Where everything stands. Run first, always |
| `new <slug> [--small] [--title "…"]` | Scaffold a build, allocating its id and recording its owner. Ask about size first |
| `id [--parse <build>]` | Preview the next build id, or name the parts of one |
| `phase <name> [--reopen]` | Advance, and print the phase's model. Refuses unsigned predecessors; `--reopen` goes back, unsigning that phase and later ones |
| `next "<text>"` | Set the immediate next action |
| `signoff [--version <v>]` | Record the developer's sign-off of the current phase; `--version` signs off publish for every build in a version |
| `version <v> [--rename <new>]` | A version's members and readiness, its document, and the go-live precheck; `--rename` gives it its go-live date |
| `check` | Validate. Run before asking for sign-off |
| `evidence <command…>` | Run a command under bash and quote it verbatim into the phase document |
| `index` | Regenerate the development index, `VERSIONS.md` and navigation |
| `abandon [build] [--dry-run] [--keep <path>]` | Stop a build for good: keep its documents, roll back its code. See `pipeline-abandon` |
| `candidates [--all]` | Quote what the last finished build left: open Won't-haves, issues, next steps |
| `format [build] [--upgrade] [--dry-run]` | Bring documents to the current templates' layout; `--upgrade` moves a build to the current format |
| `project [fact]` | Read a project fact — `stack`, `test`, `build`, `lint`, `delivery`, `deploy`, `publish`, `main`, `merge`, `commits` |
| `suggest [--build <name>] [--all]` | Read-only: the files and a repo-styled message for each commit the developer should make. Never commits |
| `hook --install` | Install the sign-off gate (once per machine; each developer on the team installs their own) |

`check` is text matching, so documents must keep their shape: requirement rows start `| M1 |`,
open questions are `O<n>`, acceptance rows start with the requirement id. The templates already do
this — fill them in, do not restructure them.

**A green `check` means the bookkeeping is consistent, not that the documents are right.** It
cannot see a design contradicting itself, a stale paragraph, or a file that should be ignored.
Those are yours to catch.

## Writing style for every document

- Hard wrap at 95 columns, breaking at clause boundaries. Review happens in diffs, and a reflowed
  paragraph is an unreviewable diff.
- Fill in the templates' HTML comments and delete them. Never leave a prompt in a finished
  document.
- Never leave `TODO` or `TBD` in a phase you are about to have signed off; `check` rejects it.
- Links between documents in a build are bare filenames: `[2-design.md](2-design.md)`.
- Refer to people by role — "the developer", "the agent" — never by name or pronoun. A project
  is shared by a team, and a name tells the next reader nothing. Who signed each phase off is
  recorded by `signoff` in the state file, not in prose.
- Plain, concise English for anything read as prose: the problem, requirements, the design, *How
  it works*, release notes. **Caveman** (terse: drop articles and filler, keep the facts) for the terse parts only:
  edit-log lines, the state file's `next`, and feedback and triage rows.
- A requirement row holds its current text. An amendment adds "(amended YYYY-MM-DD)" and puts
  the old wording and the reason in the edit log.
- Evidence quotes the lines that prove the claim. Filter inside the command —
  `pipeline evidence "cmd | grep -n key"` — so the filter is quoted too and nothing is trimmed
  by hand.

## First run in a project

A project pipeline has never seen needs setting up before its first build can be scoped: the
repository, the brief, the gate, and the choice of how small the first build should be.
**`pipeline-init` owns that**, and it is the one skill that runs before
`pipeline-requirements`.

For an existing project that simply lacks a brief, `pipeline-docs project` is enough: read whatever
documentation already exists — README, `docs/`, CONTRIBUTING — propose the brief from what you
found, confirm each fact with the developer, and **link to existing documents rather than
duplicating them**.
