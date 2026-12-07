# Abandon: stop a build or an iteration, keep its record

For when the developer says to scrap, abandon, cancel or start over, at any phase before the
build is complete. **Only the developer decides**; work going badly is put to them with a
recommendation. Not for a complete build or an iteration that passed review (undoing those is
new work), and not for going back a phase (`europa phase <name> --reopen`). If they want the work
gone without a trace, that is a different request: say abandoning keeps the record, and ask.

Abandoning:

- **Keeps the documentation**: the folder, and every documentation change made elsewhere
  (anything under `docs/`, any Markdown file). It is the record of what was tried and why it
  stopped.
- **Rolls back the code**: every other file changed since the work began returns to the commit
  before, as a **new commit**, never a reset or rewrite, so every removed line stays recoverable.
- **Closes the work**: `status: abandoned`. An abandoned build is refused by `phase` and
  `signoff`, held to bookkeeping checks only, and leaves `candidates`. An abandoned iteration
  frees the build; what it took is met by nothing until another iteration takes it or the scope
  moves it to Won't-have (C27): tell the developer which requirements.

| To stop | Command |
|---|---|
| The whole build | `europa abandon [build]` |
| The iteration in progress | `europa abandon [build] --iteration <name or number>` |

## The sequence

**1. Clean tree.** `abandon` refuses a dirty tree; the developer commits or stashes first.

**2. Show the plan:** `europa abandon [build] [--iteration <name>] --dry-run`. It names the commit
the work began after and lists each changed file as `keep`, `roll back` or `shared`. Read it; do
not trust the rule blindly:

- **Not this work's**: a fix to something else made along the way is rolled back too unless
  spared with `--keep <path>` (repeatable; a folder keeps everything in it).
- **Shared**: also changed by a teammate (merged from another branch, or by someone other than the
  owner), so kept. Put each to the developer; this work's part goes by hand, or the whole file
  with `--include-shared` once they agree.
- **Code that looks like documentation** (a Markdown file a program reads) and documentation that
  is not Markdown outside `docs/` (install notes): name each and let the developer choose.

Put the list to the developer with your recommendations and **get an explicit yes**: this
removes working code.

**3. Abandon**, with the same arguments and any `--keep`. It stages the rollback, sets the status
and `next`, and records `rolled_back: <before>..<last>`; anything can be recovered with
`git checkout <last> -- <path>`. It commits nothing.

**4. Write the record**, briefly: one dated line under the state file's *what changed* (at which
phase, the developer's reason in their words, where anything worth keeping lives; for an
iteration, in the build's state file too), and one in the current phase document's edit log.
Leave the requirement rows as they stand.

**5. Correct documentation outside the work's folder** that describes code now gone: the
README, guides, `docs/project.md`, recorded decisions. Search for what the work introduced.

**6. Check and commit, once.** `europa check`, then `europa suggest --all`, and give the
developer one commit for the rollback and the record, its subject's words
`build <name> abandoned, code back to <short before>` (or `iteration <name> of build <name>
abandoned, …`) in the repo's style.

**7. Tell the developer** what was rolled back and kept, the `rolled_back` range and how to
recover a file, and what comes next: a new iteration and the requirements it must take, or a new
build that can link to this one's documents.
