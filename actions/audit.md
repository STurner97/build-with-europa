# Audit: bring code into line with design patterns

`/europa audit [file or folder]` finds where code does a job a design pattern exists for without
the pattern, uses a pattern but breaks it, or breaks a code standard. The developer decides
each group. On its own, it makes small fixes at once and keeps anything larger for a build,
because a change to how the code fits together must be designed in full before it is made. In
a build of iterations it runs in every iteration unless the developer opted out: see *In a
build*. Every run is saved as a report. It works in any project, with or without builds.

The target is the argument, else the file open in the IDE. If neither is clear, ask.

## 1. Read the standards

The findings name nothing else:

- **The design patterns**: [../reference/patterns.md](../reference/patterns.md).
- **Comments only when absolutely necessary**, europa's rule for all code
  ([../phases/code.md](../phases/code.md#write)).
- **The project's own code standards**: the *Code standards* section of the repository's
  `CLAUDE.md`. It may add patterns the project uses (dependency injection, a data layer) and
  rules of its own. Where it and the catalogue differ, the project wins.

Then read `docs/audits/` for earlier reports on the same code. A group the developer declined
there is not proposed again unless they ask.

## 2. Find the jobs

Read the whole target; for a folder, every source file in it. **Follow what the target builds
and calls** in the same project, such as the view models it constructs, the services it calls
and its base class: the job is often done there, and a clean target can hide the problem one
step away. Audit those parts as far as the target reaches them, and list each place under its
own path.

| Kind | Example |
|---|---|
| **Missing**: the code does a pattern's job by hand | A `switch` on a type chooses the export format, repeated in three methods |
| **Broken**: a pattern is there, but a part is missing or bypassed | A Singleton with a public constructor; callers going round a Facade |
| **Standard**: a project standard is broken | `new StudentManager()` inside an action |
| **Comment**: a comment the code does not need | It says what the next line does, narrates a change, or is code commented out |

**Propose a pattern only where the code already does its job.** The evidence is lines that can
be named: the repeated `switch`, the copied construction, the polling loop. "It might need to
vary later" is not evidence. Code that needs no pattern conforms already, and an audit that adds
patterns where nothing calls for them makes the code worse.

## 3. Put the groups to the developer

Group the findings by pattern or standard: one group holds every place it applies. Give each
group its name, how many places, and the places as `path:line`, with one line each saying which
job the code does there. Name the patterns only: no explanations, no links.

Outside a build, say whether each group is a **small fix**. A small fix stays inside the files
listed, adds no class, interface or service registration, and changes nothing a caller sees: a
rename, a local extracted, a comment removed. Anything else needs designing first, so it waits
for a build.

The developer decides each group as a whole:

| Decision | Means |
|---|---|
| `agreed` | Made: now if it is a small fix (step 5); in a build, by the iteration whose design took it |
| `candidate` | Worth doing, but not here: offered when the next build is scoped |
| `declined` | Not wanted, and not proposed again |

Nothing is changed before they answer.

## 4. Write the report

Outside a build, write `docs/audits/<YYYY-MM-DD>-<area>.md` from
[../templates/audit.md](../templates/audit.md) before changing any code, so a session that
stops keeps the decisions. `<area>` is the target in a few lowercase words joined by hyphens:
`student-controller`, `registers-views`. A second run on the same area on the same day updates
that report. Commit the report with the code it led to, or alone if nothing was agreed:
[git.md](git.md). In a build, the findings go in the build's documents instead: see below.

## 5. Make the small fixes

- **Only the groups agreed as small fixes.** A fix that turns out to need more (a new class,
  another file, a change a caller sees) stops: undo it and mark the group `candidate`.
- **Behaviour stays the same.** No feature work and no unrelated tidying. Code you write
  follows the same standards, comments included.
- **One group at a time.** Build and run the tests before the first group, so a failure can be
  told from one already there, and after each: `europa project test` when the project has a
  brief, else the command `CLAUDE.md` records, else ask. If they fail, put the group right or
  undo its changes, and mark it `candidate` with the reason.
- **Keep each file's line endings and encoding.** An edit that rewrites a CRLF file as LF turns
  a five-line change into a whole-file diff. Check `git diff --stat` after each group.
- Mark each group `fixed` in the report as it lands. Then give the developer the commits:
  [git.md](git.md).

## In a build

A build of iterations applies the standards throughout. Its `0-build.md` has `standards: on`
from `europa new`, and the developer is reminded of the cost at the scope gate and can opt out
(`standards: off`). A lite build never audits. Nothing goes to `docs/audits/`: the findings
live in the build's own documents.

- **Design** audits the existing code the iteration will change: steps 1 to 3, written in the
  design's *Code standards* section in the shape of [../templates/audit.md](../templates/audit.md).
  The groups are part of the design, whatever their size, because the design is where the
  change is understood in full. The developer decides each at the design gate: `agreed`,
  `candidate` (too much for this iteration) or `declined`.
- **Code** writes to the standards and builds the agreed groups like the rest of the design.
- **Review** audits the iteration's own diff: steps 1 to 3. Each shortfall is a row in its
  *Issues found in review*, sized and handled like any other.

`europa candidates` quotes the `candidate` groups of a finished build's designs, and scope reads
`candidate` groups in `docs/audits/` from audits run outside a build. Taken into a scope, a group
is a requirement whose row names where it was found.
