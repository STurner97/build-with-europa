---
name: europa
description: The development workflow for building software in builds — scope, then iterations of design, code and review, then one publish. Formerly pipeline: read "pipeline" in older builds and conversations as this. Use for any multi-phase build work, unprompted in any repository containing docs/development/. Use when starting, resuming or putting down work ("let's build X", "I have an idea for", "what's next", "where were we", "pick up where we left off", "resume"); at any mention of a build, an iteration, a phase (scope, requirements, design, code — development in older builds — review, publish), a MoSCoW list, a Won't-have, an acceptance or a sign-off; when the developer says "looks good", "approved", "go ahead", "sign it off"; when they say to scrap, abandon or cancel a build or an iteration; when asked to set up a project, go live, or update the project brief; and whenever a request implies a feature large enough to need scoping before coding. Optional argument names a phase or action: /europa code.
---

# Europa

A build is put-downable: any phase can be stopped and picked up later, by anyone, without losing
context. Three things make that true rather than aspirational — state files that are always
current, a gate the developer passes at every phase, and a validator that notices when the
documents stop matching the work.

## Do this first, always

```
~/.claude/skills/europa/scripts/europa status
```

That answers the resume question in one call: which builds, which iteration, what phase, what is
blocked, what is next. **Then read the state file of the build you are working on — and, when an
iteration is in progress, that iteration's — before any other file.** Never infer where a build
stands from the code or from conversation history.

## Then read the file for the work

This skill is the router and the shared rules. The work of each phase and action lives in its own
file. **Read that file before doing any work in the phase** — not from memory of an earlier
session.

| Argument | File | When |
|---|---|---|
| `scope` | [phases/scope.md](phases/scope.md) | Turning an idea into an agreed scope (`1-scope`; `1-requirements` in an old build) |
| `design` | [phases/design.md](phases/design.md) | Researching and designing what an iteration takes (`2-design`) |
| `code` | [phases/code.md](phases/code.md) | Writing, verifying and accepting the code (`3-code`; `3-development` in an old build) |
| `review` | [phases/review.md](phases/review.md) | Checking the work against reality, final acceptance (`4-review`) |
| `publish` | [phases/publish.md](phases/publish.md) | Taking the build live, or packaging it (`5-publish`) |
| `signoff` | [actions/signoff.md](actions/signoff.md) | The gate at the end of every phase |
| `abandon` | [actions/abandon.md](actions/abandon.md) | Stopping a build, or one iteration, for good |
| `docs` | [actions/docs.md](actions/docs.md) | The project brief, a state file, a binding decision, the index |
| `init` | [actions/init.md](actions/init.md) | A project europa has never seen |

**With an argument** — `/europa code`, `/europa signoff` — read that file. **Without one**, run
`europa status` and read the file for the phase the build in question is in. A build that is
`awaiting-signoff` means [actions/signoff.md](actions/signoff.md). When the developer says
"looks good", "approved" or "sign it off", that is signoff too.

There is no research action. Whenever a claim about a system the developer does not control
needs proof, follow [reference/research.md](reference/research.md).

If the repository has no builds **and has never used europa** — no `docs/project.md`, little or
no documentation, maybe not even a repository yet — read [actions/init.md](actions/init.md). If
the project is set up and the developer is describing something to build, read
[phases/scope.md](phases/scope.md). If they are describing a one-line fix, do not open a build
at all: see *Scale the ceremony* below.

## Builds and iterations

| Term | Means |
|---|---|
| **Build** | The body of work that goes live together. It owns the **scope** — the problems it solves, the outcomes it must reach, and the MoSCoW requirements — and has **one publish** |
| **Iteration** | One pass of design, code and review over part of the scope: the requirements in its `takes:`. A build has as many as it needs |
| **Phase** | A step with its own document and gate. Five, numbered in the order the work runs |
| **Lite build** | One piece of work: the same five phases and gates in one folder, with no iterations, and checks rated by risk so the developer runs only those that need them. See *Lite builds* below |

| Level | Phase | Document | Gate — the developer passes it, not you | Model |
|---|---|---|---|---|
| Build | `1-scope` | `1-scope.md` | Agrees the scope: problems, outcomes, MoSCoW, Won't-have | opus |
| Iteration | `2-design` | `NN-slug/2-design.md` | Approves the design for the requirements the iteration takes | opus |
| Iteration | `3-code` | `NN-slug/3-code.md` | Accepts the iteration: its requirements accepted, tests passing, clean tree | sonnet |
| Iteration | `4-review` | `NN-slug/4-review.md` | Final acceptance passed, documents true, next steps written | opus |
| Build | `5-publish` | `5-publish.md` | Confirms the build is live and works | sonnet |

```
docs/development/<YYYY-MM-DD>.<branch>.<slug>/
  0-build.md  1-scope.md  5-publish.md
  01-<slug>/  0-iteration.md  2-design.md  3-code.md  4-review.md
  02-<slug>/  ...
```

- After `1-scope` is signed off the build is **iterating**: `europa iteration new <slug>` starts
  the next iteration.
- **Only one iteration is in progress at a time in a build.** The next starts once the last
  one's review is signed off, or it is abandoned. Several *builds* may be in progress at once.
- **Every requirement in the scope must be met by an iteration that passed review before the
  build can publish** (the coverage rule, `check` C27). What an iteration takes may change while
  the work goes on; the scope may not change except by amendment.
- Old flat builds that passed review can be **adopted** into a new build as iterations
  (`europa iteration adopt`), and go live with it. See [phases/publish.md](phases/publish.md).
- `--reopen` goes back a phase inside the iteration, or reopens the scope to change its framing.

### Lite builds

A lite build (`format: 4`, made with `europa new <slug> --lite`) is one piece of work: all five
documents in the build's own folder, every phase at the build's level, each gate signed off as
above. Its requirements are agreed as a whole at the scope's sign-off, and every check is rated
for likelihood and impact: the rating decides whether you or the developer checks it. Its final
acceptance covers only what review changed, and each phase document aims for under 150 lines.
**Read [reference/lite.md](reference/lite.md) before any work in a lite build**; each phase
file says what differs.

**Recommend lite when the work is one feature path in one area**, and a build made of
iterations when it has parts the developer would want to run and judge separately. The
developer chooses at `new`. `europa promote` turns a lite build into one made of iterations,
during scope or design only; nothing turns one back.

Code has three steps — write (tests, then code), verify (run the tests, fix), accept (the
developer checks the working output) — and moves between them at will, with no sign-off between
them. Sign-off is **not a phase**: it is the gate on every phase.

**Choosing the build.** Every command takes the build from the folder you are in, else the only
build in progress, else the only one in progress owned by the current git user. When several are
in progress the command says so: name the build as its argument (`europa status <build>`,
`europa check <build>`, `europa evidence --build <build> <command>`) or run it from inside the
build's folder. The next command `new` and `signoff` print names the build when it must.

## Old flat builds

Builds made before 7 December 2026 have all five phases in one folder (`1-requirements.md`
to `5-publish.md`) and no iterations. Their state file's `format:` is 1 or 2; a build made of
iterations has `format: 3`. They are never moved or rewritten: each finishes as it is, or is
adopted. The phase files work for them too, read at the level of the whole build — design,
code and review cover every requirement in `1-requirements.md`, and the build publishes on its
own. Builds from before the rename call code `3-development`; they keep that name, and the
dispatcher reads it as `3-code`. Older template formats and older phase models: see
[reference/migration.md](reference/migration.md).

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
| Process | Scaffold a build, advance a phase, validate, report status | **This skill** |
| Project facts | The stack, the test command, how a change reaches users and who does it, the team's branch and commit conventions, ground rules | **`docs/project.md`** |
| Judgement | Must or Should, is this design sound, what to research | **Developer and agent** |

Never put a test command, build command, deploy command or team convention in the skill. Read it
with `europa project <fact>`. If the brief does not record it, ask the developer and write it
there. A step only a person can do is recorded as `manual: <who does what>`: you prepare it and
verify it, and never try to do it yourself.

## Principles

**Write for people.** All code and documentation is human-readable and documented for future
development — people first, agents second.

**Explain the decisions.** At every gate, name the decisions that shaped the work, the reasoning,
and the alternative not taken, so the developer ends each phase understanding the build well
enough to change it.

**Evidence, not assertion.** Any claim about a system you do not control must quote the command
and output that prove it. Use `europa evidence <command>`; it captures the output verbatim,
including failures. Agents assert confidently and wrongly. The method:
[reference/research.md](reference/research.md).

**Read before you write.** In an existing codebase, read its documentation and recorded decisions
before the first conversation. **A recorded decision is binding until the developer changes it.**
Never dismiss existing documentation as legacy.

**Scale the ceremony to the work.** Some work is too small for a build at all; say so and just do
it. Work that is one feature path in one area is a *lite* build; recommend it, and let the
developer choose.

**Resist scope creep.** The Won't-have list is the only mechanism here that does this. A new idea
mid-build goes into the Won't-have list with a destination — a later iteration of this build
(none in a lite build), someone else's system, or Dropped. It does not get quietly built.

**Each build stands alone.** No build decides the scope of another. A Won't-have never goes to "a
later build", and review's next steps never write the next build's requirements. What a build
leaves behind is a candidate for the next one, agreed afresh when that one is scoped.

**Suggest, never assume.** A requirement is the developer's, agreed row by row. Where something
can be read two ways, write both readings and ask; an agent's reading, built and tested, is how
a developer loses data they meant to keep.

**Protect the developer's data and the session's environment.** A step that can delete or
overwrite the developer's real data runs on throwaway data, or after a backup, and you say so
before running it. Never cut the machine's network or move the directory the session runs in:
either ends the session. Test offline behaviour with the application's own tools instead.

## Publishing

Publishing is how a build reaches its users, and the brief says which way
(`europa project delivery`). A project that **distributes** publishes a package; putting it in
front of the public is the developer's act, and the dispatcher refuses phase names containing
`release`. A project that **deploys** publishes by going live, with the project's own publish
step — often `manual:`, done by the developer, never by you.

There are no versions. A build goes out as itself and is tagged `build/<name>`. Versions, their
stages, `VERSIONS.md` and `v<version>` tags were removed on 7 December 2026: an old build's
`version:` and `stage:` lines are read and ignored, and a build made of iterations must not have
them.

## Models and sessions

Judgement phases on Opus, building and packaging on Sonnet: `1-scope`, `2-design` and `4-review`
on **opus**; `3-code` and `5-publish` on **sonnet**.

**One session per phase.** A phase boundary is a session boundary: the state files are built so
work can be put down and picked up with nothing lost, so `europa status` and the state files are
all a fresh session needs. After a sign-off, the developer ends the session and starts the next
phase in a fresh one on its model — `claude --model sonnet` or `claude --model opus`. `europa
phase` and `europa signoff` print the model; repeat it to the developer. You cannot switch the
session yourself, so say when it is needed. Within a session, `/model <name>` also switches.

**Starting a fresh session on a phase:** run `europa status`, read the build's state file and the
iteration's, read the phase's file, and carry on from `next`. Do not rely on anything from the
previous session that is not written down.

## Commits

**The agent never makes git commits.** Not for code, documents, the state files or the index,
and not for a rollback. The developer commits. When work reaches a point that needs a commit, run
`europa suggest`. It only reads git, and prints one suggested commit per concern — the files, the
`git add`, and a message in the repo's own style (the brief's `commits` fact, else learned from
recent history). Replace `<what changed>` with a short, specific description in the same tense
and casing as the examples it shows, then give the developer the result. Never run the `git add`
or `git commit` it prints. Do it after the scope and each design are written, whenever the tests
pass in code, before asking for any sign-off, and after a sign-off rewrites a state file. Every
phase from code on is signed off against a commit, so its sign-off refuses a dirty tree, and the
refusal carries the same suggestion.

## Never cross a gate on your own

When a phase's work is done, **stop and ask**. Set `status: awaiting-signoff` in the state file
of the level the phase belongs to — the iteration's for design, code and review, the build's for
scope and publish — and put the question to the developer. Do not start the next phase because
the current one looks finished.

The dispatcher enforces this — `europa phase` refuses to enter a phase whose predecessor is
unsigned — and a `Stop` hook refuses to let a turn end with the bookkeeping adrift. A blocked
turn is released by fixing what it reports, never by switching the hook off. Both are backstops.
The gate is yours to respect.

## When scope changes mid-build

It will: acceptance testing is where the developer discovers what they actually want. Every change
goes one of two ways, and never into the code silently:

- **Deferred** — into the scope's Won't-have list with a destination: a later iteration of this
  build (not in a lite build, which has none), someone else's system, or Dropped.
- **Requirement changed** — the row in `1-scope.md` is amended in place, its Agreed cell goes back
  to `proposed`, and the edit log says what changed and why. The developer re-agrees it, and the
  cell takes the new date. A signed-off scope is not reopened for this; the amendment and the
  re-agreement are the record. (In an old build the row is in `1-requirements.md`.) In a lite
  build there is no Agreed cell: the row is rewritten, and the edit log's dated line names the
  change and the developer's yes.

An iteration never grows the scope by itself: what it takes must already be in the scope (C29).

## When a build is abandoned

Sometimes the right outcome is to stop — a whole build, or one iteration. Only the developer
decides that. When they do, follow [actions/abandon.md](actions/abandon.md): the documents are
kept as the record of what was tried, the code is rolled back with a new commit, never a rewrite,
and the work goes on in a new iteration or a new build.

## Documents describe the present

A phase document describes the work **as it is now**. When something changes, rewrite the
section; do not stack corrections under it, strike rows through, or renumber lists out of order.

History lives in one place per document: its **Edit log**, at the end — when the document changed
and what changed, one dated line each (`- **2026-10-08** — M4 narrowed to what is feasible`).
Every phase document has one, and `check` refuses a sign-off without a dated entry. A state
file's *what changed during the build* (or *iteration*) is the history at that level: one dated
line per decision, pointing at where the detail lives, never retelling it. A document that reads
as a log is one nobody reads.

**Record each fact once.** The same decision written into the state file, the requirement row,
the decisions list and the edit log is four things to keep true and four times the reading for
every session that follows. Write it where it belongs and link to it.

## The state files

`0-build.md` in the build's folder, and `0-iteration.md` in each iteration's. Read first, written
continuously. Flat `key: value` front matter, then prose for people. Full reference:
[reference/state-file.md](reference/state-file.md).

A build's folder is `<YYYY-MM-DD>.<branch>.<slug>` — `2026-12-07.teacher-dashboard.deep-insights`
— and its owner is recorded in `owner:`. An iteration's is `<NN>-<slug>` inside it. `europa new`
and `europa iteration new` make them; **never write or guess a name**. Old builds keep the names
they were given (`ST261019.recognition.01.recognition`, `01-legacy`).

The build's `iteration:` names the iteration in progress, or is blank. The iteration's `takes:`
lists the scope's requirement ids it delivers.

The one line that matters most is `next`. "Phase 2, in progress" tells a returning reader nothing.
"The developer reviews the M4 split" tells them where to put their hands. Keep it true.

Keep `blocked_on` honest too: if you are waiting on an answer, record the question as `O<n>` in
the state file's open questions and name it in `blocked_on`.

## The dispatcher

`~/.claude/skills/europa/scripts/europa` — bookkeeping only; it never writes content.
Full reference: [reference/dispatcher.md](reference/dispatcher.md).

| Command | Use |
|---|---|
| `status [build]` | Where everything stands. Run first, always |
| `new <slug> [--lite] [--title "…"]` | Start a build: its folder, state file and owner. `--lite` makes a lite build; the developer chooses |
| `promote [build] [--slug <slug>]` | Make a lite build one made of iterations, during scope or design only. The developer decides |
| `iteration new <slug> [build] [--title "…"]` | Start the next iteration, once the scope is signed off and no other is in progress |
| `iteration adopt <old build>... [build]` | Take old flat builds that passed review in as iterations |
| `phase <name> [build] [--reopen] [--iteration <name>]` | Advance, and print the phase's model. Refuses unsigned predecessors; `--reopen` goes back |
| `next "<text>"` | Set the immediate next action |
| `signoff [build]` | Record the developer's sign-off of the phase in progress, at whichever level it is |
| `check [build]` | Validate. Run before asking for sign-off |
| `evidence [--build <build>] <command…>` | Run a command under bash and quote it verbatim into the phase document |
| `index` | Regenerate the development index and navigation |
| `abandon [build] [--iteration <name>] [--dry-run] [--keep <path>]` | Stop a build or an iteration for good: keep its documents, roll back its code |
| `candidates [--all]` | Quote what the last finished build left: open Won't-haves, issues, next steps |
| `format [build] [--upgrade] [--dry-run]` | Old flat builds only: bring documents to the current flat layout |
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
- Links between documents are relative: `[2-design.md](2-design.md)` inside an iteration,
  `[1-scope.md](../1-scope.md)` from an iteration to its build.
- Refer to people by role — "the developer", "the agent" — never by name or pronoun. A project
  is shared by a team, and a name tells the next reader nothing. Who signed each phase off is
  recorded by `signoff` in the state file, not in prose.
- Plain, concise English for anything read as prose: the problems, requirements, the design, *How
  it works*, release notes. **Caveman** (terse: drop articles and filler, keep the facts) for the
  terse parts only: edit-log lines, a state file's `next`, and feedback and triage rows.
- A requirement row holds its current text. An amendment adds "(amended YYYY-MM-DD)" and puts
  the old wording and the reason in the edit log.
- Evidence quotes the lines that prove the claim. Filter inside the command —
  `europa evidence "cmd | grep -n key"` — so the filter is quoted too and nothing is trimmed
  by hand.
