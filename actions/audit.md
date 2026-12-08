# Audit: bring code into line with design patterns

`/europa audit [file or folder]` finds where code does a job a design pattern exists for without
the pattern, uses a pattern but breaks it, or breaks one of the project's own code standards.
The developer agrees what to change, group by group, and only that is changed. Every run is
saved as a report. It works in any project, with or without builds, and a build never runs it
unless the developer asks.

The target is the argument, else the file open in the IDE. If neither is clear, ask.

## 1. Read the standards

Two sources, and the findings name nothing else:

- **The design patterns** below: the 22 of the standard catalogue.
- **The project's own code standards**: the *Code standards* section of the repository's
  `CLAUDE.md`. It may add patterns the project uses (dependency injection, a data layer) and
  rules of its own (naming, layout, indentation). Where it and the catalogue differ, the
  project wins. If the repository has no such section, audit against the catalogue alone.

Then read `docs/audits/` for earlier reports on the same code. A group the developer declined
there is not proposed again unless they ask.

## 2. Find the jobs

Read the whole target. For a folder, every source file in it. Read the code a pattern touches
(a base class, the service registration) as well, but audit only the target.

A finding is one of three kinds:

| Kind | Example |
|---|---|
| **Missing**: the code does a pattern's job by hand | A `switch` on a type chooses the export format, repeated in three methods |
| **Broken**: a pattern is there, but a part is missing or bypassed | A Singleton with a public constructor; callers going round a Facade |
| **Standard**: a rule in the project's code standards is broken | `new StudentManager()` inside an action |

**Propose a pattern only where the code already does its job.** The evidence is lines that can
be named: the repeated `switch`, the copied construction, the polling loop. "It might need to
vary later" is not evidence. Code that needs no pattern conforms already, and an audit that adds
patterns where nothing calls for them makes the code worse.

**Use the form the language or framework already has.** Iterator is `IEnumerable` or a
generator, Observer is an event or a callback, Singleton is a DI singleton registration. A
hand-written version of something the platform provides is itself a finding.

### The catalogue

| Pattern | The job, done by hand without it |
|---|---|
| **Creational** | |
| Factory Method | Callers decide which concrete class to construct, with the same condition each time |
| Abstract Factory | Families of related objects are created together, chosen by the same test in several places |
| Builder | An object is assembled in steps: long constructors, many optional parameters, half-built objects passed around |
| Prototype | Objects are copied field by field by hand |
| Singleton | One shared instance is managed by hand: static fields, null checks, locks |
| **Structural** | |
| Adapter | One interface's calls or data are converted to another's at every call site |
| Bridge | A class hierarchy multiplies along two independent dimensions |
| Composite | A tree of parts and wholes is walked with type checks |
| Decorator | The same behaviour (logging, caching, retries) is wrapped round calls in method after method |
| Facade | Callers repeat the same sequence of calls into a subsystem |
| Flyweight | Many objects carry identical state, duplicated in memory |
| Proxy | Callers do access checks, lazy loading or caching round an object themselves |
| **Behavioural** | |
| Chain of Responsibility | A long `if`/`else` runs checks in order, each handling the case or passing it on |
| Command | Actions to queue, log, undo or retry are passed round as strings or flags |
| Iterator | Callers walk a collection's internals by hand |
| Mediator | Many objects call each other directly, so none can change alone |
| Memento | An object's state is saved and restored by copying its fields from outside |
| Observer | Objects poll another for changes, or one method calls every interested party by name |
| State | Behaviour is chosen by a `switch` on a status field, repeated in several methods |
| Strategy | An algorithm is chosen in place by `if` or `switch` among interchangeable variants |
| Template Method | Several methods follow the same steps and differ in one or two |
| Visitor | Operations over a fixed set of types are done with type checks scattered across the code |

## 3. Put the groups to the developer

Group the findings by pattern or standard: one group holds every place it applies. Give each
group its name, how many places, and the places as `path:line`. For each place, give one line
saying which job the code does there. Name the patterns only: no explanations, no links.

The developer agrees or declines each group as a whole. Nothing is changed before they answer.

A group too large to change safely in one sitting, across dozens of files, is better done as a
build. Say so: it stays open in the report as a candidate.

## 4. Write the report

Write `docs/audits/<YYYY-MM-DD>-<area>.md` before changing any code, so a session that stops
keeps the decisions. `<area>` is the target in a few lowercase words joined by hyphens:
`student-controller`, `registers-views`. A second run on the same area on the same day
updates that report.

```markdown
# Audit: <area>, <YYYY-MM-DD>

Target: `<path>`. Standards: the design patterns, and `CLAUDE.md` *Code standards*.

| Group | Kind | Places | Decision |
|---|---|---|---|
| Strategy | Missing | 3 | agreed |
| Dependency injection | Standard | 14 | declined |

## Strategy

- `src/Exports/ExportService.cs:42` — chooses the file format with a switch on the type
- ...
```

**Decision** is one of `open`, `agreed`, `declined` or `fixed`. Commit the report with the
code it led to, or alone if nothing was agreed: [git.md](git.md).

## 5. Change what was agreed

- **Behaviour stays the same.** A pattern changes the structure, never what the code does. No
  feature work, no unrelated tidying, and the comments stay.
- **One group at a time.** After each one, build and run the tests: `europa project test` when
  the project has a brief, else the command `CLAUDE.md` records, else ask. If they fail, put
  the group right or undo its changes, and mark it `open` with the reason.
- **Outside the target only when the pattern needs it**: registering a service, a shared base
  class, an interface. Say so in the group before changing it.
- Mark each group `fixed` in the report as it lands. Then give the developer the commits:
  [git.md](git.md).

## In a build

Only when the developer asks. The audit's changes count as code in the iteration that is in
progress only when the code is in that iteration's scope. Any other findings stay open in the
report, and scope reads `docs/audits/` for candidates, like any other idea. Nothing from a
report is built without being agreed in a scope.
