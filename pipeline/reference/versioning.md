## Version numbering scheme

<!-- The default scheme. Keep the half that matches the project's delivery (pipeline project
     delivery) and delete the other; the project owns this section from then on. -->

A **build** is a unit of development work. A **version** is several builds delivered together.
For a project that distributes, it is what people install. For a project that deploys, it is
the builds that go live together, in one go-live. A build that goes live alone, or publishes
nothing, records `version: none`.

### A project that deploys

A version is named by its **go-live date**, `YYYY-MM-DD`: for example `2026-11-02`, tagged
`v2026-11-02`. A second go-live on the same day is `2026-11-02.2`.

- Until the date is known, the version carries a **working name**: lowercase words joined by
  hyphens, for the work it gathers (`teacher-dashboard`). When it goes live it is renamed to the
  date, before the sign-off tags it: `pipeline version <working name> --rename <YYYY-MM-DD>`.
  Every member, the version document and the links to it follow. The sign-off refuses a
  version that is not a date (C31), so a forgotten rename never tags the working name.
- Dates are unique without coordination, where a counter is not: two branches pick the same
  next number.
- Each build that will go live with others names the version in design. It waits in publish
  (`status: awaiting-version`) until every member is ready, and one sign-off completes them all.

### A project that distributes

#### Format

`MAJOR.MINOR.PATCH`, with an optional `-STAGE` suffix: for example `0.1.0-alpha` or `1.0.0`.

- **MAJOR** goes up only for a **full** release. Every full release is a new major version,
  `X.0.0`, with no suffix. Before the first full release MAJOR is `0`, so `1.0.0` is the first.
  It is a deliberate decision, not a side effect of a build.
- **MINOR** goes up when a release adds a body of new scope.
- **PATCH** goes up for fixes only, with no new behaviour.

#### Stages

**STAGE** is `alpha` or `beta`. A version with no suffix is **full**.

- **alpha**: for developer testing. In progress; more builds are needed. Not public.
- **beta**: for public or third-party testing. Mostly feature complete; one or two builds may
  remain.
- **full**: the public, final release of that major version. Feature complete.

Work after a full release, towards the next one, carries a suffix again: after `1.0.0`, for
example, `1.1.0-alpha`, then `1.2.0-beta`, then `2.0.0`.

The stage is judged against the project's roadmap or agreed scope, not against a count of builds.
The developer chooses it.

#### Where the version lives

<!-- Project-specific: the file that holds the version string, and everywhere the build stamps it
     (a manifest, an About screen, a --version flag, the distributable's name). -->

Each published version is tagged `v<VERSION>` when its publish phase is signed off. Build tags
(`build/<id>.<slug>`) are separate. The state file of each build records `version:` and `stage:`,
or `version: none` for a build that publishes nothing, so the table above can match versions to
builds.

#### Choosing the next number

Design proposes the version from the build's scope; publish confirms it, or revises it with a
reason if the scope moved.

- A release that adds a body of scope: bump MINOR.
- A release that only fixes defects: bump PATCH.
- Moving from alpha to beta, or from beta to full, changes the stage suffix; the number changes
  only as the rules above say.
- Before `1.0.0`, MINOR releases may change behaviour. Each release note says what changed.
- A number once published is never reused. A withdrawn version is replaced by the next number.
