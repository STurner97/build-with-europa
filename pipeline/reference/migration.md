# Migrating

## To versions (format 3)

Builds written before versions live directly under `docs/development/<id>.<slug>/` and carry
`size`, `version` and `stage` in their front matter. Each one moves into the version it goes live
with, which the developer names:

```
pipeline format --upgrade                                  # lists what needs moving
pipeline format --upgrade <old build> --version <name>     # moves one
```

It creates the version on the current branch if it does not exist, moves the folder to
`docs/development/<name>/<NN>-<slug>/`, drops the retired keys, renames *Owed to publish* to
*Owed to go-live*, and adds the extra `../` to links out of the folder where that makes them
resolve. A build that had reached `5-publish` ends at `4-review`, reviewed: publish is now the
version's. Its `5-publish.md` stays in the folder; fold its go-live checklist, release notes,
delivery test rows (as *Live checks*, named `<NN>/<id>`) and rollback into `version.md`, then
delete it. `docs/development/README.md` and `VERSIONS.md` are no longer generated; delete them
once read. Then `pipeline check`, and the developer commits.

A small build is moved by hand: start a small version and carry its record across.

Rehearse on a throwaway clone first. Everyone who works in the project updates their skills on
the same day: older skills read format 3 as wrong, and their hook would block.

## From the five-phase model

The first version of pipeline had five phases: `1-requirements`, `2-design`, `3-implementation`,
`4-testing`, `5-review`. It now has four. Implementation and testing became one cycled
`3-development` phase, because acceptance testing kept finding what unit tests could not and kept
feeding back into the code, and review moved up to `4-review`.

The dispatcher refuses the old names and says where their work now lives. A build started under
the old model is migrated by hand, once:

| Old | New | What to do |
|---|---|---|
| `3-implementation` | `3-development` | Rename the document. Add the **Acceptance** table from `templates/3-development.md`, with a real verdict for every Must (C17) |
| `4-testing` | `3-development` | Fold its acceptance table and decisions into `3-development.md`; delete the document |
| `5-review` | `4-review` | Rename the document |

In the state file: replace the old names in `phase` and `signed_off`, and fix the `gate` line. If
`3-implementation` (or `4-testing`) was already signed off, `3-development` is signed off — record
the accepted commit as `accepted:` if the tree was committed at the time. Fix links to renamed files,
run `pipeline index` to rebuild navigation, and `pipeline check`.

Record the migration in the state file's *what changed during the build*, so a returning reader is
not surprised by a document that changed its name.

## From four phases to five

`5-publish` was added after review, and every phase document gained an **Edit log**. A build that
has not completed simply continues: after `4-review` is signed off, `pipeline phase 5-publish`.
Before signing anything else off, add an `## Edit log` section with at least one dated entry to
each existing phase document, and the **Final acceptance** and **Next steps** sections to
`4-review.md` (see the templates).

## Composite build ids, owners and delivery

No migration. New builds get a composite id (`ST261019.master.01.slug`) and an `owner:`; builds
named `NN-slug` keep their names, tags and links, and are read as before. A build with no owner
is held to the gate in every developer's sessions, as before.

The brief gained `delivery`, `main`, `merge` and `commits` rows, all optional: a dash keeps the
old behaviour. Publish's *Distributable*, *Install test* and *Withdrawing it* became *What was
delivered*, *Delivery test* and *Rolling back*; `check` accepts either heading, and
`pipeline format` renames them in place. C14's "command not found" is now C26, which the hook
does not block on.

## Formats, and format 1 to 2

A build's state file records the template **format** it was written to (`format:`; none means
1). Checks added in a later format apply only to builds of that format or newer, so a finished
build is judged by the rules it was written under and never starts failing because the skill
moved on.

Format 2 added: the requirement tables' **Accepted by** and **Agreed** columns (C22), the
design's **Version** section and a planned `version:` (C23), the review's **Requirements met**
table (C24) and the delivery test rows it owes publish (C25). It renamed *Slice plan* to
*Feature plan* and *Slices* to *Features*.

Moving a build across is a script, not hand work:

```
pipeline format <build> --dry-run     # what would change
pipeline format <build>               # layout only: order, renamed headings, missing sections
pipeline format <build> --upgrade     # also set format: 2, so the new checks apply
```

`format` adds a missing section with the line `_Not recorded: added by pipeline format._` and
changes no sentence anyone wrote. Upgrade an in-progress build, then fill in what the new
checks ask for; leave finished builds on their own format. `pipeline status` notes any
unfinished build still on an older format.
