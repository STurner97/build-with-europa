# Audit: bring code into line with design patterns

`/europa audit [file or folder]` finds where code does a job a design pattern exists for without
the pattern, uses a pattern but breaks it, or breaks a code standard. In a build of iterations
it runs in every iteration unless the developer opted out: see *In a build*. On its own, it
makes small fixes at once and offers a lite build for anything larger, because a change to how
the code fits together must be designed in full before it is made. It works in any project,
with or without builds.

The target is the argument, else the file open in the IDE. If neither is clear, ask.

## 1. Read the standards

The findings name nothing else:

- **The design patterns**: [../reference/patterns.md](../reference/patterns.md).
- **Comments only when absolutely necessary**, europa's rule for all code
  ([../phases/code.md](../phases/code.md#write)).
- **The project's own code standards**: the *Code standards* section of the repository's
  `CLAUDE.md`. It may add patterns the project uses (dependency injection, a data layer) and
  rules of its own. Where it and the catalogue differ, the project wins.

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

Say whether each group is a **small fix**. A small fix stays inside the files listed, adds no
class, interface or service registration, and changes nothing a caller sees: a rename, a local
extracted, a comment removed. Anything else needs designing first.

The developer decides each small fix: make it, or leave it. Nothing is changed before they
answer.

## 4. Make the small fixes

- **Only the small fixes they agreed.** One that turns out to need more (a new class, another
  file, a change a caller sees) stops: undo it, and it joins the larger groups.
- **Behaviour stays the same.** No feature work and no unrelated tidying. Code you write
  follows the same standards, comments included.
- **One group at a time.** Build and run the tests before the first group, so a failure can be
  told from one already there, and after each: `europa project test` when the project has a
  brief, else the command `CLAUDE.md` records, else ask. If they fail, put the group right or
  undo its changes.
- **Keep each file's line endings and encoding.** An edit that rewrites a CRLF file as LF turns
  a five-line change into a whole-file diff. Check `git diff --stat` after each group.
- Then give the developer the commits: [git.md](git.md).

## 5. Offer a lite build for the rest

When larger groups are left, offer to open a lite build for them. If the developer says yes,
`europa new <slug> --lite` and scope it ([../phases/scope.md](../phases/scope.md)): the groups
and their places are its *Problem*, and each group they want is a requirement, worded as the
outcome and accepted when behaviour is unchanged and the tests pass. Its design chooses the
form of each pattern. If they say no, nothing is recorded: a later build's audit finds the same
code again when it changes it.

## In a build

A build of iterations applies the standards throughout. Its `0-build.md` has `standards: on`
from `europa new`, and the developer is reminded of the cost at the scope gate and can opt out
(`standards: off`). A lite build has no `standards:` and never audits; one opened by step 5 is
the audit's work, not an audit. The findings live in the build's own documents.

- **Design** audits the existing code the iteration will change: steps 1 to 3, written in the
  design's *Code standards* section. The groups are part of the design, whatever their size,
  because the design is where the change is understood in full. The developer decides each at
  the design gate: `agreed`, `candidate` (too much for this iteration) or `declined`. A group
  declined in an earlier iteration's design is not proposed again unless they ask.
- **Code** writes to the standards and builds the agreed groups like the rest of the design.
- **Review** audits the iteration's own diff: steps 1 to 3. Each shortfall is a row in its
  *Issues found in review*, sized and handled like any other.

`europa candidates` quotes the `candidate` groups of a finished build's designs, so the next
scope offers them. Taken in, a group is a requirement whose row names the design it came from.
