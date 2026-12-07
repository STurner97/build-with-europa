# Old builds

A build is never rewritten to suit a newer process. Its `format:` decides which rules it is
checked by, so a finished build never starts failing because the skill moved on. Read this when a
build's documents or state file use an older shape.

## Retired phase names

The first model had `3-implementation`, `4-testing` and `5-review`; the dispatcher refuses them
and says where their work went. Such a build is migrated by hand, once:

| Old | New | What to do |
|---|---|---|
| `3-implementation` | `3-development` | Rename the document; add the **Acceptance** table with a real verdict for every Must (C17) |
| `4-testing` | `3-development` | Fold its acceptance table and decisions into `3-development.md`; delete it |
| `5-review` | `4-review` | Rename the document |

Replace the names in `phase` and `signed_off`, fix `gate` and links, record `accepted:` if the
tree was committed when implementation was signed off, run `europa index` and `europa check`, and
note the migration under *what changed during the build*.

A build from before `5-publish` existed continues to it after review. Before its next sign-off,
each phase document needs an `## Edit log` with a dated entry, and `4-review.md` the **Final
acceptance** and **Next steps** sections.

## Format 1 to 2

Format 2 added the requirement tables' **Accepted by** and **Agreed** columns (C22), the review's
**Requirements met** (C24) and the delivery rows it owes publish (C25), and renamed *Slice plan*
to *Feature plan*. Publish's *Distributable*, *Install test* and *Withdrawing it* became *What was
delivered*, *Delivery test* and *Rolling back*; `check` accepts either. Moving an in-progress
build across is a script; leave finished builds alone:

```
europa format <build> --dry-run     # what would change
europa format <build>               # layout only: order, renamed headings, missing sections
europa format <build> --upgrade     # also set format: 2, so the new checks apply
```

A missing section is added with `_Not recorded: added by europa format._`; no sentence is changed.

## Changes with no migration

- **`3-development` became `3-code`.** A build already using `3-development` keeps the name in its
  state file and document; the dispatcher reads it as `3-code`.
- **Pipeline became Europa.** `<!-- pipeline:nav -->` fences and `git config pipeline.initials`
  are still read. Read "pipeline" in older documents as europa.
- **Builds of iterations, and one skill.** `europa new` makes builds of iterations (`format: 3`)
  or lite builds (`format: 4`); old flat builds finish as they are or are adopted. The separate
  skills (`europa-code` and the rest) became files of this one: read a document's `europa-code`
  as `/europa code`.
- **Versions retired.** A build is tagged `build/<name>`; `version:` and `stage:` are ignored, and
  `VERSIONS.md` is left where old documents link to it.
- **Composite ids and owners.** Builds named `NN-slug` keep their names; one with no `owner:` is
  held to the gate in every developer's sessions.
