---
name: europa
description: The development workflow for building software in builds — scope, then iterations of design, code and review, then one publish; or a lite build for one piece of work. Formerly pipeline: read "pipeline" in older builds and conversations as this. Use for any multi-phase build work, unprompted in any repository containing docs/development/: starting, resuming or putting down work; any mention of a build, an iteration, a phase, a MoSCoW list, a Won't-have, an acceptance or a sign-off, including the developer approving a phase; scrapping a build or an iteration; setting up a project, going live or updating the project brief; a commit due or a merge conflict in docs/development; auditing code against design patterns or code standards; improving Europa itself after a session showed a gap; and any request for a feature large enough to need scoping first. Optional argument names a phase or action: /europa code.
---

# Europa

A build can be put down at any phase and picked up later, by anyone, with nothing lost. Three
things make that true: state files that are always current, a gate the developer passes at
every phase, and a validator that notices when the documents stop matching the work.

## Start here, every time

```
~/.claude/skills/europa/scripts/europa status
```

Then read the state file of the build you are working on (`0-build.md`) and, when an iteration
is in progress, its `0-iteration.md`, before any other file. Never infer where a build stands
from the code or the conversation. Then **read the file for the work** before doing any of it,
not from memory of an earlier session:

| Argument | File | When |
|---|---|---|
| `scope` | [phases/scope.md](phases/scope.md) | Turning an idea into an agreed scope |
| `design` | [phases/design.md](phases/design.md) | Research, and the design |
| `code` | [phases/code.md](phases/code.md) | Write, verify, and the developer's acceptance |
| `review` | [phases/review.md](phases/review.md) | Documents checked against reality, final acceptance |
| `publish` | [phases/publish.md](phases/publish.md) | Going live, or packaging |
| `signoff` | [actions/signoff.md](actions/signoff.md) | The gate at the end of every phase; "looks good", "approved" |
| `abandon` | [actions/abandon.md](actions/abandon.md) | Stopping a build or an iteration for good |
| `docs` | [actions/docs.md](actions/docs.md) | The project brief, a state file, a binding decision, the index |
| `init` | [actions/init.md](actions/init.md) | A project that has never used europa (no `docs/project.md`) |
| `git` | [actions/git.md](actions/git.md) | Turning pending changes into commits: the groups, the messages, the commands |
| `resolve` | [actions/resolve.md](actions/resolve.md) | A merge that conflicts in `docs/development/` or the brief |
| `audit` | [actions/audit.md](actions/audit.md) | Code against design patterns and code standards: in every iteration of a build (`standards: on`), or when asked |
| `improve` | [actions/improve.md](actions/improve.md) | Changing Europa itself after this session showed a gap: a rule or check that let a mistake through, or a step that was awkward |

With no argument, read the file for the phase the build is in; `awaiting-signoff` means
signoff. A new idea in a set-up project means scope. A one-line fix needs no build: say so and
do it. Whenever a claim about a system the developer does not control needs proof, follow
[reference/research.md](reference/research.md).

## Builds

| Level | Phase | Document | Gate: the developer passes it, not you | Model |
|---|---|---|---|---|
| Build | `1-scope` | `1-scope.md` | Agrees problems, outcomes, MoSCoW and Won't-have | opus |
| Iteration | `2-design` | `NN-slug/2-design.md` | Approves the design of what the iteration `takes:` | opus |
| Iteration | `3-code` | `NN-slug/3-code.md` | Accepts the iteration: requirements accepted, tests pass, clean tree | sonnet |
| Iteration | `4-review` | `NN-slug/4-review.md` | Passes the final acceptance; documents true, next steps written | opus |
| Build | `5-publish` | `5-publish.md` | Confirms the build is live and works | sonnet |

```
docs/development/<YYYY-MM-DD>.<branch>.<slug>/
  0-build.md  1-scope.md  5-publish.md
  01-<slug>/  0-iteration.md  2-design.md  3-code.md  4-review.md
```

- **A build** (`format: 3`) owns the scope and has one publish. After the scope's sign-off it
  is `iterating`; `europa iteration new <slug>` starts each iteration. One iteration at a time
  per build; several builds may run at once.
- **Every M, S and C must be met by an iteration that passed review before publish** (C27).
  An iteration takes only what the scope holds (C29); the scope changes only by amendment.
- **A lite build** (`format: 4`, `europa new <slug> --lite`) is one piece of work: the same five
  phases and gates in one folder, no iterations, and every check rated so the developer runs
  only those that need them. **Read [reference/lite.md](reference/lite.md) before any work in
  one.** Recommend lite for one feature path in one area, iterations when the work has parts
  the developer would want to run and judge separately; the developer chooses. `europa promote`
  turns lite into iterations during scope or design only.
- **Old flat builds** (`format:` 1 or 2, before 7 December 2026) have every phase in one folder,
  `1-requirements` for scope and often `3-development` for code. They finish as they are, read
  at the level of the whole build, or are adopted into a new build (`europa iteration adopt`).
  Never rewrite one to suit a newer process. See [reference/migration.md](reference/migration.md).

Commands find the build from the folder you are in, else the only build in progress, else the
only one you own. When several are in progress, name it: `europa check <build>`,
`europa evidence --build <build> <command>`.

## Rules

**The developer decides; you make deciding easy.** The developer is the build's `owner:`: they
own scope, priorities, design choices, acceptance and every sign-off. Put each choice as
options with a recommendation and the trade-off. They do only what needs a person: a
judgement, an action in the running app, a look at a screen. Everything you can run, you run.
Leave a teammate's build, merged in from their branch, to them.

**Never cross a gate on your own.** When a phase's work is done, set `status: awaiting-signoff`
in the state file of its level, put the question to the developer, and stop. `europa phase`
refuses an unsigned predecessor and a `Stop` hook blocks a turn that leaves bookkeeping adrift:
release it by fixing what it reports, never by switching it off.

**Never commit.** Not code, documents, state files, the index or a rollback. When a commit is
due, follow [actions/git.md](actions/git.md): group the pending files by change, write each
message, and give the developer the commands. Never run them yourself.

**Project facts live in `docs/project.md`**, read with `europa project <fact>`: the stack, the
test, build and deploy commands, how a change reaches users, branch and commit conventions.
Never put one in the skill or invent one. If the brief lacks it, ask and record it there. A
step only a person can do is `manual: <who does what>`: prepare it, verify it, never attempt it.

**Evidence, not assertion.** Every claim about a system you do not control quotes the command
and output that prove it, captured with `europa evidence`. A failed command is evidence too.

**Read before you write.** Read the project's documentation and recorded decisions first, and
the earlier builds that worked in the same area: `europa history` finds them, in scope and in
design. A recorded decision binds until the developer changes it; never dismiss documentation
as legacy.

**Suggest, never assume.** Every requirement is the developer's. Where something reads two ways,
write both readings and ask.

**Resist scope creep.** A new idea mid-build goes into the Won't-have list with a destination
(a later iteration of this build, someone else's system, or Dropped), or becomes an amendment:
the row in `1-scope.md` is rewritten, its Agreed cell goes back to `proposed`, the edit log says
why, and the developer re-agrees it (a lite build has neither later iterations nor Agreed
cells: see lite.md). Nothing is quietly built.

**Each build stands alone.** No build decides another's scope: never "a later build". What a
build leaves behind is a candidate for the next, agreed afresh.

**Protect data and the session.** A step that can delete or overwrite real data runs on
throwaway data or after a backup, and you say which before running it. Never cut the network
or move the directory the session runs in; test offline behaviour with the app's own tools.

**Publishing** follows `europa project delivery`. Putting a distributable in front of the public
is the developer's act, and phase names containing `release` are refused. A build is tagged
`build/<name>`; there are no versions.

**Abandoning** is the developer's decision only: [actions/abandon.md](actions/abandon.md).

## Sessions and models

One session per phase. After a sign-off, tell the developer to start the next phase fresh on
its model, as `europa phase` and `europa signoff` print it: `claude --model opus` for scope,
design and review, `claude --model sonnet` for code and publish. You cannot switch it yourself.
A fresh session needs only `europa status`, the state files and the phase's file; rely on
nothing from an earlier session that is not written down.

## Documents

- **Describe the present.** When something changes, rewrite the section: no corrections stacked
  underneath, no struck rows, no renumbering. History goes in the document's **Edit log**, one
  dated line each (`- **2026-10-08** — M4 narrowed to what is feasible`), and in the state
  file's *what changed* list, one dated line pointing at the detail. `check` wants a dated entry
  before sign-off.
- **Record each fact once**, where it belongs, and link to it.
- **State files** ([reference/state-file.md](reference/state-file.md)) are flat `key: value`
  front matter, then prose. `next` is the most important line: "the developer reviews the M4
  split", never "phase 2 in progress". An unanswered question is an `O<n>` in the open
  questions, named in `blocked_on`. Folder names come from `europa new` and
  `europa iteration new` only: never write or guess one.
- **Keep the templates' shape**: `check` matches text (rows start `| M1 |`, questions are
  `O<n>`). Answer the HTML-comment prompts, then delete them. No `TODO` or `TBD` at a gate.
- **Change a document with the Edit tool**, one exact passage at a time: it fails loudly when
  the text is not there and cannot leave a file blank. Never rewrite a whole document from a
  script. Until the developer's first commit, a document has no other copy. If a script must
  write one, it writes a temporary file, checks it (headings, row ids), then renames it into
  place, and it fails rather than write anything else. When `check` reports a document damaged
  (C33) or a requirement gone (C34), restore what was there from git or this session; never
  write new content to clear the check.
- **A green `check` means the bookkeeping is consistent, not that the documents are right.** A
  design that contradicts itself or a stale paragraph is yours to catch.
- Hard wrap at 95 columns at clause boundaries, so diffs stay reviewable. Relative links.
- Refer to people by role ("the developer", "the agent"), never by name or pronoun.
- Plain, concise English for prose. Terse caveman style only for edit-log lines, `next`, and
  feedback and triage rows.
- Filter evidence inside the command (`europa evidence "cmd | grep -n key"`), never by hand.

## The dispatcher

`~/.claude/skills/europa/scripts/europa` does bookkeeping only and never writes content. Full
reference, including every check code: [reference/dispatcher.md](reference/dispatcher.md).

| Command | Use |
|---|---|
| `status [build]` | Where everything stands. Run first |
| `update --check` | Before `new`: is a newer Europa available? Never pulls |
| `new <slug> [--lite] [--title "…"]` | Start a build. The developer chooses lite or not |
| `promote [build] [--slug <slug>]` | Lite to iterations, in scope or design only. The developer decides |
| `iteration new <slug> [build]` | Start the next iteration |
| `iteration adopt <old build>... [build]` | Take old flat builds that passed review in as iterations |
| `phase <name> [build] [--reopen]` | Enter a phase; prints its model. `--reopen` goes back |
| `next "<text>"` | Set the next action |
| `check [build]` | Validate. Run before asking for sign-off |
| `signoff [build]` | Record the developer's sign-off of the phase in progress |
| `evidence [--build <b>] <command…>` | Run a command; quote it and its output in the phase document |
| `git` | What is waiting to be committed, and the files to keep out. Read-only (was `suggest`) |
| `resolve [--dry-run]` | Settle merge conflicts in europa's documents that need no judgement. Never stages |
| `candidates [--all]` | What the last finished build left for the next |
| `history <path\|word>...` | Earlier builds that changed those files or wrote about them. Read them first |
| `abandon [build] [--iteration <n>] [--dry-run] [--keep <path>]` | Stop for good; keep documents, roll back code |
| `project [fact]` | Read a project fact |
| `index` | Regenerate the development index and navigation |
| `format [build] [--upgrade]` | Old flat builds only: the current flat layout |
| `hook --install` | Install the sign-off gate, once per machine |
