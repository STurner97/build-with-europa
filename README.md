# Europa

A Claude Code skill for building software in builds that can be put down and picked up again.
Each build has a scope, then one or more iterations of design, code and review, then one
publish. A smaller job can be a lite build. The developer signs off every phase, and Claude
never moves past a sign-off by itself. [SKILL.md](SKILL.md) gives the full workflow.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- Python 3.9 or later. The dispatcher uses only the standard library, so there is nothing to
  `pip install`.
- git

## Install

1. Clone the repository into your Claude Code skills folder. The folder must be named
   `europa`, because the skill runs its dispatcher from that path:

   ```
   git clone https://github.com/STurner97/build-with-europa.git ~/.claude/skills/europa
   ```

2. Install the sign-off gate. Do this once on each machine. It adds a `Stop` hook to
   `~/.claude/settings.json`:

   ```
   ~/.claude/skills/europa/scripts/europa hook --install
   ```

3. Start a new Claude Code session. `/europa` should now be listed as a skill.

Each developer on a team installs Europa on their own machine. You do not need to add anything
to the project's repository. Europa writes `docs/project.md` and `docs/development/` there the
first time you use it in that project.

## Use

In a project, describe what you want to build, or type `/europa`. In a project Europa has not
seen before, Claude starts with the project brief. To see where every build stands:

```
~/.claude/skills/europa/scripts/europa status
```

## Update

Claude checks for a newer Europa before it starts each new build, and offers to update it. To
see what is new yourself, without changing anything:

```
~/.claude/skills/europa/scripts/europa update --check
```

To update:

```
git -C ~/.claude/skills/europa pull
```

## Uninstall

```
~/.claude/skills/europa/scripts/europa hook --uninstall
rm -rf ~/.claude/skills/europa
```

The documents of your builds stay in each project's `docs/development/`.

## Tests

```
cd ~/.claude/skills/europa/scripts && python3 -m unittest discover -s tests -q
```
