# Git: turn pending changes into commits

The developer commits; you never do. You never run `git add`, `commit`, `push`, `merge`, `tag`,
`reset` or `stash`. You read what is pending, decide the commits, write their messages, and give
the developer the commands to run or change. This works in any repository, with or without
builds.

## 1. Assess

Run `europa git`. It lists every pending file: modified, new, deleted or renamed, and whether it
is staged or part staged. It sets apart the files that stay out of every commit, and it says
which form the messages take. Then read what changed: `git diff` for unstaged work,
`git diff --cached` for staged work, and the new files themselves. Never open a file listed as
"may hold secrets".

Files kept out are the developer's to decide, and you name them in the handover:

| Kept out | What you say |
|---|---|
| May hold secrets | Its name only, never its contents. The developer checks it |
| Run-time output | The `.gitignore` entry that stops it showing again |
| Large or binary | That it is large or binary, so the developer decides whether it belongs |
| A teammate's build | Whose it is: they commit their own build's documents |

When a merge is under way, settle it first: [resolve.md](resolve.md).

## 2. Group

One commit per intended change. Group by what the change does, never by folder: a feature's
controller, view, script and tests are one commit wherever they sit.

- **Each commit leaves the project working.** Code goes with its tests; a rename goes with every
  file that refers to the new name.
- **Build documents go with the code they describe.** A documents-only commit is right only
  when there is no code: a scope, a design, or the state files and index a sign-off rewrote.
- **Unrelated changes are separate commits**, even small ones. A file holding two unrelated
  changes goes whole with the change it mostly serves.

## 3. Write the message

The brief's `commits` fact decides the form when it records one: `europa git` shows it. Fill in
its parts and write the rest by the rules below. Without one, best practice:

1. **An imperative subject**: *Add*, *Stop*, *Show*, *Remove*, *Allow*. Capitalised, about 50
   characters, never over 72, no full stop.
2. **The outcome only.** What is different now for whoever uses or reads it. Name the screen,
   feature, rule or data in the team's words. Never the steps taken to get there.
3. **No internal references.** No requirement, feature, issue or check ids (M4, F2, I1, MC3), no
   build ids or titles, no phase or workflow terms (`3-code`, design agreed, review, sign-off),
   and no file names unless the file itself is the subject.
4. **Nothing about time.** No date, day, "today", "tomorrow", "now", "for the release", "after
   the incident" or "identified on 21-07-2026". A commit records what changed; git records when,
   and a time word is wrong by the next day.
5. **Specific verbs.** Never `Update`, `Fix` or `Change` on their own, and never `misc`,
   `tweaks` or `WIP`.
6. **One line, no body.**
7. **Nothing the project does not use**: no `feat:` prefixes, emoji or ticket numbers unless the
   brief's form has them.

| Weak | Better |
|---|---|
| `Fix bug` | `Stop rounding invoice lines before adding them up` |
| `F2 built, M4 amended` | `Match invoice search from the start of a word` |
| `Invoice export: design signed off` | `Plan overnight invoice exports` |
| `Review: I1 fixed, final acceptance passed` | `Round invoice totals once, after adding lines` |
| `Update docs` | `List the config change invoice exports need` |
| `Go-live set for tomorrow` | `Plan the invoice export go-live` |
| `Fix issue identified on 21-07-2026` | `Stop invoice totals doubling VAT` |

## 4. Hand over

For each commit, give one line saying what it changes, then its commands. Say nothing about how
you grouped the commits.

````
Stop rounding invoice lines before adding them up

```
cd /path/to/repo
git add -- src/Invoices/Totals.cs tests/Invoices/TotalsTests.cs
git commit -m "Stop rounding invoice lines before adding them up" -- src/Invoices/Totals.cs tests/Invoices/TotalsTests.cs
```
````

- `cd` to the repository root that `europa git` names: the paths are relative to it.
- The same paths after `git commit --`, so each commit takes only its own files, whatever else
  is staged. Name deleted files too: `git add` records the deletion.
- Quote paths with spaces. Give the commits in the order they should be made.
- Then list the files kept out, as in step 1.

## History is part of the record

- Never amend, rebase, squash or force-push a commit a state file names (`accepted:`) or a tag
  points at (`build/<name>`). C18 checks the accepted commit still exists. A project that
  squashes or rebases on merge records it in the brief's `merge` fact, and C18 allows it.
- Undo is a new commit, never a reset: [abandon.md](abandon.md) and the publish rollback.
- Branches follow the brief's `main` and `merge` facts.
