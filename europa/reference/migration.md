# Migrating a build from the five-phase model

The first version of this workflow had five phases: `1-requirements`, `2-design`, `3-implementation`,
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
run `europa index` to rebuild navigation, and `europa check`.

Record the migration in the state file's *what changed during the build*, so a returning reader is
not surprised by a document that changed its name.

## From four phases to five

`5-publish` was added after review, and every phase document gained an **Edit log**. A build that
has not completed simply continues: after `4-review` is signed off, `europa phase 5-publish`.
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
`europa format` renames them in place. C14's "command not found" is now C26, which the hook
does not block on.

## Formats, and format 1 to 2

A build's state file records the template **format** it was written to (`format:`; none means
1). Checks added in a later format apply only to builds of that format or newer, so a finished
build is judged by the rules it was written under and never starts failing because the skill
moved on.

Format 2 added: the requirement tables' **Accepted by** and **Agreed** columns (C22), the
design's **Version** section and a planned `version:` (C23, retired with versions on 7 December
2026), the review's **Requirements met**
table (C24) and the delivery test rows it owes publish (C25). It renamed *Slice plan* to
*Feature plan* and *Slices* to *Features*.

Moving a build across is a script, not hand work:

```
europa format <build> --dry-run     # what would change
europa format <build>               # layout only: order, renamed headings, missing sections
europa format <build> --upgrade     # also set format: 2, so the new checks apply
```

`format` adds a missing section with the line `_Not recorded: added by europa format._` and
changes no sentence anyone wrote. Upgrade an in-progress build, then fill in what the new
checks ask for; leave finished builds on their own format. `europa status` notes any
unfinished build still on an older format.

## From development to code

On 7 December 2026 `3-development` became `3-code`, and the skill `europa-develop` became
`europa-code`. The phase now has three steps it moves between at will (write, verify, accept),
recorded in the state file's `step:` line.

No migration, deliberately: a build is never changed to suit a new process. A build that already
uses `3-development` keeps it. The dispatcher reads `3-development` in its state file as `3-code`
and writes it back as `3-development`, uses its `3-development.md` as the phase document, and
calls that document "Development" in navigation. `europa phase 3-development` is accepted as
`3-code`. A build that had not reached phase 3 by then goes through `3-code` like a new one.
`step:` is set the next time `europa phase 3-code` runs, in any build.

The suite was renamed from pipeline to Europa on the same day. Fences already written as
`<!-- pipeline:nav -->` are kept as written, `git config pipeline.initials` is still read, and
`index` no longer rewrites the navigation of an abandoned build.

## Builds of iterations, and one skill

Also on 7 December 2026, a build stopped being one pass through five phases with a planned
version. A new build is scoped once (`1-scope.md`), delivered in iterations of design, code and
review (`NN-slug/` folders, each with its own `0-iteration.md`), and published once. Versions were
retired with it. The details are in [state-file.md](state-file.md) and the europa skill's
`SKILL.md`.

No migration here either. A build's `format:` decides which kind it is: 1 or 2 is an old flat
build and is read, checked and indexed exactly as before; `europa new` makes only builds of
iterations (`format: 3`). An unfinished old build carries on as it is, or a new build takes it as
a finished iteration with `europa iteration adopt` once its review is signed off (D13).

The eleven skills became one. `europa-requirements`, `europa-design`, `europa-code`,
`europa-review`, `europa-publish`, `europa-signoff`, `europa-abandon`, `europa-docs`,
`europa-init` and `europa-research` are now files of the `europa` skill — `phases/`, `actions/`
and `reference/research.md` — read by its router. Ask for one with an argument: `/europa code`,
`/europa signoff`, `/europa docs project`. Where an older build document names a skill such as
`europa-code`, read it as `/europa code`.
