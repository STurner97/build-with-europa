---
name: pipeline-live
description: After the developer has merged an approved version and put it live — walk every live check with the developer, record what went live, and sign the version off as live, which tags it where it went live. Use when the developer says a version is live, deployed or published, or asks to record live checks or tag a version. Mechanical by design; runs on Haiku.
model: haiku
---

# Live

**Load the `pipeline` skill first if you have not.** Then `pipeline version show`. The version
must be approved, and the developer must have merged it and gone live. **You never deploy and
never touch a database.**

## 1. Confirm it is merged

`pipeline version show` prints the merge command. Ask the developer to pull the main branch so
the local copy is current. If `pipeline check <version>` reports C28, it is not merged yet: stop
and say so.

## 2. Walk the live checks

The rows are already written in `version.md`'s *Live checks*. For each one, in order, tell the
developer exactly what to do and what to look for, wait, and record what they saw as the result:
`Pass`, `Pass with a limit` (say the limit), or `Failed` (say what happened). Never a guess.

A failure is the developer's call: fix forward in a new version, or roll back using *Rolling
back*. Record their decision in the edit log.

## 3. Record what went live

*What went live*: the commit, which applications, which environment, when, and who. A dated
edit-log line.

## 4. Sign off

Set `status: awaiting-signoff`, run `pipeline check <version>`, quote its banner, and ask. On the
developer's yes:

```
~/.claude/skills/pipeline/scripts/pipeline signoff <version>
```

It tags `v<name>` on the commit where the version arrived in the main branch. Pass on the push
command it prints, and run `pipeline suggest` for the live record, which the developer commits on
the branch.
