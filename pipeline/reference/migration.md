# Migrating a build from the five-phase model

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
