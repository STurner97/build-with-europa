---
name: pipeline
description: The development workflow router for coding projects, built as Branch → Version → Builds — load this FIRST for any version or build work, before any other pipeline-* skill. Not for CI/CD or data pipelines, and not for writing Claude skills. Use when starting, resuming, or putting down a piece of work: "let's build X", "I have an idea for", "what's next", "where were we", "pick up where we left off", "resume", or any mention of a version, a build, a phase (requirements, design, development, review), publish, go-live, a MoSCoW list, UAT or a sign-off. Also use unprompted in any repository containing docs/development/, and whenever a request implies a feature large enough to need scoping before coding.
---

# Pipeline

**Branch → Version → Builds.** A branch holds versions over time. A **version** is a body of new
features that goes live together. A **build** is one scoped cycle inside it. Documents live beside
the code, so any step can be put down and picked up by anyone with nothing lost.

## Do this first, always

```
~/.claude/skills/pipeline/scripts/pipeline status
```

It shows this branch's versions and their builds, and what is next. Read the version's
`version.md`, then the build's `0-build.md`, before any other file. Never infer where work stands
from the code or the conversation. `status --all` shows every branch the clone knows.

- **No `docs/project.md`, little or no documentation:** a first run. Go to `pipeline-init`.
- **No version on this branch:** go to `pipeline-version`.
- **A one-line fix, an investigation, a hand-run script, a skill:** no version at all (type
  *None*). Just do it.

## The flow

| Step | The developer types | Model | What happens |
|---|---|---|---|
| Branch | — | — | The developer creates it with git |
| Version | `/pipeline-version` | Sonnet | The developer names it (the branch name is the usual start) and picks **standard** or **small** |
| Build: requirements | `/pipeline-requirements` | Opus | This build's MoSCoW, drawn from the version's scope; later items go back to the scope |
| Build: design | `/pipeline-design` | Opus | Evidence-backed research, the design, a feature plan |
| Build: development | `/pipeline-develop` | Sonnet | Tests first, built feature by feature, each accepted by the developer through UAT |
| Build: review | `/pipeline-review` | Opus | Documents true to the build, project docs updated, **the build committed**, final acceptance |
| *Another build, or publish* | | | **The developer decides** |
| Publish | `/pipeline-publish` | Sonnet | One go-live checklist, release notes, live checks, precheck; the version **approved** at a commit |
| Merge, go live | — | — | **The developer**, by hand: merges the approved commit, follows the checklist |
| Live | `/pipeline-live` | Haiku | Every live check walked and recorded; the version tagged `v<name>` where it went live |
| Small version | `/pipeline-small` | Sonnet | One change in one file and one session; one sign-off approves it, then merge, go live, live |

**One step per session.** After a sign-off the developer ends the session and starts the next
step fresh with the slash command and model the sign-off banner names. A skill pins its model
only for the turn it loads in; say when `/model` is needed.

**Rules the dispatcher enforces.** A branch has at most one version in progress; an approved
version waiting to go live may sit beside it. Versions on a branch go live in order. A version
is approved only when every build in it is reviewed and its scope is closed. What merges is the
**approved commit**, so later work on the branch never goes live by accident. The tag goes on the
commit on the main branch where the version arrived.

## Who does what

| | The developer | The agent |
|---|---|---|
| Decides | Scope, every name (versions, builds), the front end, the architecture, when or whether a version goes live, every sign-off | Nothing that is the developer's |
| Does | Only what needs a person: UAT, a look at a screen, a merge, a go-live, the commits | Everything else: research, proposals, code, tests, every command, keeping documents true |

**Advise, never decide.** Put each choice as options with a recommendation and the trade-off.
Suggest names; the developer picks them. Where a requirement can be read two ways, write both
and ask: an agent's reading, built and tested, is how a developer loses data they meant to keep.

## Gates are a big deal

Every sign-off is the developer's, and must look like it. Before asking, run `pipeline check`;
with the work set to `status: awaiting-signoff` and clean, it prints a 🚦 banner. **Quote the
banner verbatim at the top of the message**, then the gate message from `pipeline-signoff`.
Then **stop**. Never start the next step because this one looks finished. The ✅ banner
`signoff` prints goes to the developer verbatim too: it names the next slash command and model.

## Every document change is linked

After any write, list each file you created or changed as a clickable link with a few words on
what changed: a relative markdown link for repo files (`[2-design.md](docs/development/v/01-x/2-design.md)`),
the complete absolute path for scratchpad files. Every dispatcher command prints the paths it
wrote, so link those too. The developer should never have to hunt for what changed.

## Commits

**The agent never makes git commits.** The developer commits. Commits are suggested **at review**,
for the whole build (code and documents), with `pipeline suggest`, which prints one commit per
concern in the repo's style; fill in `<what changed>` and give them to the developer. Also
suggest them after a sign-off rewrites a state file, before publish's approval, and before a
small version's sign-off. The developer may commit whenever they like in between.

## What owns what

| Category | Lives in |
|---|---|
| Process: versions, builds, phases, checks | **These skills** |
| Project facts: stack, test command, who publishes and how, main branch, commit style, ground rules | **`docs/project.md`**, read with `pipeline project <fact>` |
| Judgement: Must or Should, is this design sound | **The developer and the agent** |

Never put a project's command or convention in a skill. A step only a person can do is recorded as
`manual: <who does what>`: you prepare it and verify it, never do it.

## Principles

- **Read before you write.** Read a project's docs and recorded decisions first; a recorded
  decision binds until the developer changes it.
- **Evidence, not assertion.** A claim about a system you do not control quotes the command and
  output that prove it: `pipeline evidence <command>`.
- **Resist scope creep.** A new idea goes into the Won't-have list with a destination, or into the
  version's scope for a later build. Never quietly into the code.
- **Protect the developer's data.** Anything that can delete or overwrite runs on throwaway data
  or after a backup, and you say which before running it.
- **Spend tokens where judgement is.** Read only what the step needs; quote dispatcher output
  instead of re-reading files; keep documents short.

## Documents describe the present

A document describes the work **as it is now**; rewrite a section when it changes. History lives
in each document's dated **Edit log** and the state file's *What changed during the build*. Record
each fact once and link to it. Hard wrap at 95 columns. Refer to people by role ("the developer"),
never by name. No `TODO`/`TBD` in anything heading for sign-off. Plain English for prose; terse
caveman for edit-log lines, `next` and triage rows.

## Where things live

```
docs/project.md                                   the brief: the project's facts
docs/development/<version>/version.md             the version: scope, builds, go-live, live checks
docs/development/<version>/<NN>-<build>/0-build.md   a build's state file, then 1- to 4- documents
```

`check` is text matching: keep the templates' shape (`| M1 |` rows, `O<n>` questions). A green
`check` means the bookkeeping is consistent, not that the documents are right.

Every command: [reference/dispatcher.md](reference/dispatcher.md). State files:
[reference/state-file.md](reference/state-file.md). Older builds move into a version with
`pipeline format --upgrade`: [reference/migration.md](reference/migration.md).
