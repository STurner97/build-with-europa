# Resolve: merge conflicts in europa's documents

For when a merge, rebase or cherry-pick stops on conflicts in `docs/development/` or
`docs/project.md`: two branches that both ran builds have met. Conflicts in code are not this
action's. List them to the developer and resolve them as for any code, with them.

## 1. The dispatcher settles what needs no judgement

```
europa resolve --dry-run
europa resolve
```

It merges each conflicted document section by section from git's three versions of it
(common base, ours, theirs), and settles:

| What | How |
|---|---|
| The index and navigation headers | Generated: `index` rewrites them once nothing is left |
| *Edit log*, *What changed during …* | Both sides' entries kept; a dated entry goes in by its date |
| *Evidence* | Both sides' blocks kept, ours first |
| Front matter | Key by key, so keys changed on different sides never conflict; `updated` takes the later date. The keys that record a gate (`phase`, `status`, `signed_off` and the like) are one decision: taken whole from one side, or left |
| Table rows keyed by their first cell (requirements, the brief's facts) | Row by row |
| Anything else git can merge line by line | As git would |

It writes the working tree only. It never stages or commits, and it leaves alone a file that
has changed since the merge, so you can run it again safely. It prints what it settled, what is
left, and the `git add` for the developer.

## 2. Decide what is left, with the developer

What is left is a real disagreement: the same key, row or paragraph changed both ways. The
markers are around just that part. Put each one to the developer as its own question: both
sides, which branch each came from, and your recommendation.

| Conflict | Recommend |
|---|---|
| `next`, `blocked_on`, `gate` | Whichever is true of the build after the merge. Often a new `next` that covers both |
| `phase`, `status`, `signed_off`, `signed_off_by`, `accepted` | Never by guess: they record a gate. Ask the build's owner which sign-off happened, on which commit |
| A requirement row | An amendment: rewrite the row, set Agreed back to `proposed`, re-agree it |
| A fact in the brief | The team's fact: ask, and on a team ask whoever owns the brief |
| A paragraph | Merge the meaning, not the lines. The document describes the present |
| A teammate's build | Theirs: take their branch's side and tell them |

Never settle a conflict by dropping an edit-log entry, a *What changed* line, or evidence.

## 3. Finish

Run `europa resolve` again: with nothing left, it regenerates the index. Then `europa check`
(C32 finds any conflict marker still in a build's documents) and give the developer the
`git add` it printed and the merge commit. See [git.md](git.md).
