# Improve: change Europa from what happened in this session

`/europa improve [what]` changes Europa itself after something in this session showed a gap: a
mistake its rules or checks let through, a check whose message misled, a step that was awkward,
a rule that is missing. The developer decides what changes. A subagent makes a sizeable
change, so this session keeps its context and its build, and the skill is changed by an agent
that reads it as it stands.

It is not a build: Europa is changed directly, never through a build of its own. A build in
progress is left as it is, and work on it goes on afterwards.

The skill folder is the folder that holds this skill's `SKILL.md`, normally
`~/.claude/skills/europa`. Below it is called `<skill>`.

## 1. Establish what happened

From this session, write down the facts: what was done, the command and its output, and what
Europa's rules and `check` said or did not say. When the gap is about what a check catches,
test it on a scratch copy, never on the project:

```
S=$(mktemp -d) && cp -R docs "$S"/ && cd "$S" && git init -q -b main
<skill>/scripts/europa check
```

Then damage the copy the way the session did, and run `check` again. Quote both results.

## 2. Find where it belongs

Read the parts of Europa the change would touch: `SKILL.md` for a rule that holds everywhere, a
file in `phases/` or `actions/` for one step, a template, or the dispatcher in `scripts/` for a
check. Make sure it is not covered already. A rule that exists but was not followed needs a
check, or a clearer place, not a second copy.

## 3. Let the developer decide

Put the possible changes to the developer as options, each with where it goes and its
trade-off, and recommend one. Wait for the answer. Only what the developer chooses is built;
record what they turned down in the brief, so the subagent does not build it.

If the developer wants the change later, write the brief of step 4 to
`<skill>/HANDOVER-<slug>.md` and stop. The file stays uncommitted. A later `/europa improve`
reads it as the brief, confirms the decision with the developer, then goes on at step 5. Delete
it once the change is made or turned down.

## 4. Write the brief

The subagent knows only the brief, so it must stand alone:

```
Goal: <one sentence: what Europa does differently after this change>
What happened: <the facts from step 1, with the commands and their output>
Decided: <the option the developer chose; the options turned down>
Where: <the files from step 2, and why each>
Rules:
- Change <skill> directly. Never commit or push, and never touch the project's repository.
- Europa is published. Write no project name, person, path or fact from this project into it;
  refer to people by role.
- Change files with the Edit tool. Prose follows SKILL.md's Documents rules: plain English,
  hard wrap at 95 columns, describe the present.
- A dispatcher change comes with a test in scripts/tests. A new check code goes in
  reference/dispatcher.md. Run: cd <skill>/scripts && python3 -m unittest discover -s tests -q
- Make only the decided change. List anything else you notice as a suggestion; do not make it.
Report: each file changed and why; the last lines of the test run; anything not done, and why;
suggestions.
```

## 5. Make the change

Give a change that spans several files, or the dispatcher and its tests, to one general-purpose
subagent with the brief. Make a change of a line or two in one document yourself, under the
brief's rules. Once a subagent has the change, do not make it yourself as well.

## 6. Check what it did

When it reports, read the change, not only the report:

- `git -C <skill> status --short` and `git -C <skill> diff`: only the files the brief named,
  and only the decided change.
- Run the tests yourself.
- Search the diff for this project's name and paths: none may appear.

If something is wrong, send it back to the same subagent, saying what and why.

## 7. Hand over

Tell the developer what changed, file by file, and the test result. A change to the dispatcher,
or to a file read when needed (phases, actions, reference, templates), works at once; a change
to `SKILL.md` is read from the next `/europa` or the next session.
Then give the commit for `<skill>`, written as [git.md](git.md) says. Never run it. Go back to
the build where it was left.
