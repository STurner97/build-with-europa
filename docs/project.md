# Pipeline skills

The Claude Code skills that run the pipeline workflow (`pipeline` and its `pipeline-*` phase
skills), and the dispatcher script behind them (`pipeline/scripts/pipeline`). A developer's
Claude Code sessions load these skills from `~/.claude/skills`, which is a checkout of this
repository on `main`. A change reaches its users when it lands on `main` there.

## Facts

| Fact | Value |
|---|---|
| stack | Python 3 standard library (dispatcher, hook), Markdown (skills, references, templates) |
| test | python3 -m unittest discover -s pipeline/scripts/tests |
| build | — |
| lint | — |
| delivery | deploy |
| deploy | — |
| publish | manual: the developer merges the build's branch to main in ~/.claude/skills and pushes to origin |
| main | main |
| merge | merge |
| commits | — |
| docs | [pipeline/SKILL.md](../pipeline/SKILL.md) and [pipeline/reference/](../pipeline/reference/) |

## Ground rules

- **`~/.claude/skills` is live.** Every Claude Code session on the machine loads the skills from
  it, and the `Stop` hook runs `pipeline/hooks/gate.py` from it. Never edit it, or switch its
  branch, during a build. Builds are developed in a separate git worktree on their own branch,
  and reach `~/.claude/skills` only through the publish step.
- **Projects already using pipeline must keep validating.** A change to `check` or the templates
  must not fail a build that was valid before it; a new rule applies from a new template format
  (`format:`), and `pipeline format --upgrade` moves a build across.
- **Process lives here, project facts never do.** No skill may hold a project's commands or
  conventions; they belong in that project's `docs/project.md` (see *What owns what* in
  [pipeline/SKILL.md](../pipeline/SKILL.md)).
- The dispatcher uses the Python standard library only.

## Where the documentation is

- [pipeline/SKILL.md](../pipeline/SKILL.md): the workflow, roles, phases and principles.
- [pipeline/reference/dispatcher.md](../pipeline/reference/dispatcher.md): every command and
  every `check` rule.
- [pipeline/reference/state-file.md](../pipeline/reference/state-file.md): the state file.
- [pipeline/reference/versioning.md](../pipeline/reference/versioning.md): the default version
  scheme.
- [pipeline/templates/](../pipeline/templates/): the phase document templates `check` reads.
