# Build __ID__ — Phase 5: Publish

<!-- europa:nav -->
<!-- /europa:nav -->

<!-- Publish happens once per build: everything its iterations built goes out together. It
     starts once every iteration has passed review and every requirement in 1-scope.md is met by
     one (check C27). Nothing is numbered: the build goes out as itself, and sign-off tags it
     build/<name>. -->

## What goes out

<!-- One row per iteration: what it took from the scope and the review that passed it. -->

| Iteration | Takes | Review |
|---|---|---|

## What was delivered

<!-- Done with the project's own publish step (europa project publish), never one invented
     here. A manual: step is the developer's: the agent prepares a go-live checklist (the commit,
     config and data steps in order, the rollback) and verifies afterwards. Read the brief's
     delivery fact (europa project delivery) for which kind of publish this is.
     distribute: what was produced, where it is, and its checksum.
     deploy: the commit that went live, to which environment, when, and who put it there. -->

## Release notes

<!-- For the people who will use it, not for developers: what they can now do, what changed, what
     is known not to work. Drawn from the iterations above. -->

## Delivery test

<!-- Real results, as a user meets the build. The agent drives what it can; the developer does
     what needs a person. Every requirement an iteration's 4-review.md owes to publish gets a row
     naming its id (check C25).
     distribute: an install test. The developer installs the distributable as a user would,
     following its install notes, and runs it. A shortcut, such as a deploy script instead of
     the notes, needs the developer's agreement and is recorded as "Pass with a limit".
     deploy: a live check. The build as users reach it on the live environment, after the
     go-live -- including the parts the agent cannot reach, which the developer reports. -->

| # | Check | Result |
|---|---|---|

## Rolling back

<!-- How to take this back if it turns out to be wrong: withdraw the distributable, or redeploy
     the previous commit and undo any data step. -->

## Edit log

<!-- When this document changed and what changed, newest last, one caveman line each:
     - **YYYY-MM-DD** — what changed, and why if it is not obvious.
     check requires at least one dated entry before sign-off. -->

## Evidence
