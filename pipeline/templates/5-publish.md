# Build __ID__ — Phase 5: Publish

<!-- pipeline:nav -->
<!-- /pipeline:nav -->

## Version

<!-- The version, also recorded in the state file as version: (and stage: for a distributable).
     Design planned it; say here if publish revised it, and why. Read the brief's delivery fact
     (pipeline project delivery) for which kind of publish this is.
     distribute -- alpha: developer testing, not public. beta: public or third-party testing.
       full: the public, final release, a new major version.
     deploy -- no stage; the version follows the project's scheme in VERSIONS.md, often none.
     If this build publishes nothing, say so here and why, and record version: none. -->

| | |
|---|---|
| Version |  |
| Stage |  |
| Planned at design |  |
| Previous version |  |
| Builds included |  |

## What was delivered

<!-- Done with the project's own publish step (pipeline project publish), never one invented
     here. A manual: step is the developer's: the agent prepares a go-live checklist (the commit,
     config and data steps in order, the rollback) and verifies afterwards.
     distribute: what was produced, where it is, and its checksum.
     deploy: the commit that went live, to which environment, when, and who put it there. -->

## Release notes

<!-- For the people who will use it, not for developers: what they can now do, what changed, what
     is known not to work. Drawn from the builds included. -->

## Delivery test

<!-- Real results, as a user meets the build. The agent drives what it can; the developer does
     what needs a person. Every requirement 4-review.md owes to publish gets a row naming its id.
     distribute: an install test. The developer installs the distributable as a user would,
     following its install notes, and runs it. A shortcut, such as a deploy script instead of
     the notes, needs the developer's agreement and is recorded as "Pass with a limit".
     deploy: a live check. The build as users reach it on the live environment, after the
     go-live -- including the parts the agent cannot reach, which the developer reports. -->

| # | Check | Result |
|---|---|---|

## Also in this commit

<!-- Deploy only, and only when needed: unfinished builds that are in the commit going live but
     are not going live with this build. One row each, with the reason it can go live; the agent
     may draft it with Agreed as proposed, and only the developer's yes makes it a date. -->

| Build | Phase in the commit | Why it can go live | Agreed |
|---|---|---|---|

## Rolling back

<!-- How to take this back if it turns out to be wrong: withdraw the version, or redeploy the
     previous commit and undo any data step. -->

## Edit log

<!-- When this document changed and what changed, newest last, one caveman line each:
     - **YYYY-MM-DD** — what changed, and why if it is not obvious.
     check requires at least one dated entry before sign-off. -->

## Evidence
