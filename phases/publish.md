# Phase 5: Publish

Deliver the build to its users, once, when every iteration is through: package a distributable
and install-test it, or go live and check it live, the way the brief says. Write one go-live
checklist and the release notes, then complete and tag the build. Model: **sonnet**.

A fresh session reads the build's state file, `1-scope.md`, every iteration's `4-review.md`
(*Requirements met*, *Next steps*) and their designs for the data and configuration steps. An
**old flat build** publishes alone from its own `5-publish.md`, unless it was adopted: then it
goes live with the build that adopted it.

## Coverage first

`europa phase 5-publish` refuses, naming each gap, until every M, S and C in `1-scope.md` is met
by an iteration that passed review, with a passing *Now* (C27). An unmet requirement is taken by
another iteration, or moved to Won't-have by amendment. `--force` is the developer's choice and
is recorded; the sign-off still needs coverage.

## What publishing means, and who does it

`europa project delivery`: **`distribute`** (a package people install, proved by an **install
test**; putting it in front of the public is the developer's act), **`deploy`** (live on the
service users reach, proved by a **live check**) or **`none`**. A dash with a publish command
means `distribute`. If neither is recorded and the project could deliver, ask and record it.

`europa project publish`:

- **A command**: run it. Never invent one.
- **`manual: …`**: the developer does it, and no one else; you may have no way to reach where it
  goes and must not try. Prepare everything, wait until they say it is done, then verify.
- **Nothing recorded**: ask what publishing means here and who does it, and record it.
- **Nothing to deliver yet**: say so in `5-publish.md` with the reason, and go to the gate.

Fill in *What goes out*: one row per iteration and adopted build, with what it took and the
review that passed it.

## Distribute

Run the publish command and record what was produced, where, and its checksum under **What was
delivered**, with `europa evidence`. Then the **install test** under **Delivery test**: the
developer installs it fresh, **following its install notes**, and runs it; you drive what you
can. A shortcut (a deploy script, an install over an old one) needs the developer's agreement
and is recorded as `Pass with a limit`.

## Deploy

1. **Merged first.** When the brief records `main`, confirm the build's branch is merged by the
   team's process. Tags belong on the commit that went live.
2. **One go-live checklist** drawn from every iteration: the commit, configuration changes,
   every data or schema step in order across iterations, and a way back for each.
3. **Go live** with the publish command, or for `manual:` hand the developer the checklist and
   stop until they say it is done. Never deploy around them.
4. **The live check** under **Delivery test**: the build as users reach it. Drive what you can
   reach; tell the developer exactly what to do and look for, and record what they saw.
5. **What was delivered**: the commit, environment, when, and who.

## Release notes, delivery rows, the way back

**Release notes** are for the people who use it: what they can do now, what changed, what is
known not to work, drawn from every iteration. Every requirement a review owes to publish gets a
**Delivery test** row naming its id, with a real result (C25); an adopted build's are cited as
`<id>/<requirement>`. **Rolling back**: withdraw the distributable, or redeploy the previous
commit and undo every data step in reverse order.

## Adopted builds

`europa iteration adopt <old build>... [build]`, after the scope's sign-off and before publish,
takes old flat builds whose review is signed off as iterations; their folders stay put. The scope
cites what each met as `<id>/<requirement>`, and its review's *Now* counts. Signing off this
publish signs off each adopted build's publish, records `published_by:` and tags it: the one
change ever made to an old build's files.

## Lite builds

Publish follows the build's own review, whose *Requirements met* is the whole account of
coverage: no C27, no *What goes out*. Every **Delivery test** row is rated
([../reference/lite.md](../reference/lite.md#rated-checks)): a live check you can prove with
quoted evidence may be an agent row; anything needing the developer's eyes on the live service,
or touching live data, is theirs. Each requirement review owes has a row keyed by its id (C25).
Aim for under 150 lines, evidence not counted.

## The gate

Put the release notes and delivery test results to the developer, then
[sign-off](../actions/signoff.md). It completes the build, tags it `build/<name>` and prints the
push command. Give the developer a commit for the state files it rewrites
([git.md](../actions/git.md)).
