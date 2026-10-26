---
version: __VERSION__
type: standard
branch: __BRANCH__
step: build
status: in-progress
format: __FORMAT__
signed_off: 
gate: __GATE__
next: __NEXT__
blocked_on: 
updated: __DATE__
---

# Version __VERSION__

**Read this file first.** It says what this version is for, which builds it holds, what is
still to come, and how it goes live. Each build's own state is in its folder's `0-build.md`.

## What this version is

<!-- One paragraph, in the developer's terms: the body of new features this version delivers,
     and who it is for. Its scope is not known at the start; it grows as builds are scoped. -->

## Scope

<!-- The features this version is meant to deliver, one row each. Each build's requirements take
     rows from here and add rows for later in this version. Status: planned (no build has it
     yet), the build that has it (01-slt-oversight), done, moved to <version>, or dropped. Publish
     is refused while a row is still planned. -->

| # | Feature | Status |
|---|---|---|

## Builds

<!-- pipeline:builds -->
<!-- /pipeline:builds -->

## Go-live checklist

<!-- Written at publish, once every build is reviewed. One ordered list for the whole version,
     drawn from every build's design and review: the commit to merge, which applications to
     publish, configuration, data steps in the order they run, and the way back for each. Each
     step names the build it comes from. -->

## Release notes

<!-- For the people who use it: what they can now do, what changed, what is known not to work.
     Drawn from every build's acceptance and known issues. -->

## Live checks

<!-- One row per check only the live version can prove: every requirement a build's review owes
     to go-live (named <NN>/<id>, e.g. 01/M3), and any smoke check of the main path. Written at
     publish with the result "waits for go-live"; given a real result after the go-live. -->

| # | Check | What to do and look for | Result |
|---|---|---|---|

## Also in this commit

<!-- Unfinished builds from other versions that are in the commit going live. One row each, with
     the reason it can go live anyway. The agent may draft the reason with Agreed as proposed;
     only the developer's yes makes it a date. A build that cannot go live is taken out instead. -->

| Build | Phase in the commit | Why it can go live | Agreed |
|---|---|---|---|

## Rolling back

<!-- How to take the whole version back: redeploy the previous commit, and undo each data step. -->

## What went live

<!-- After the go-live: the commit, which applications, which environment, when, and who put it
     there. -->

## Open questions

| # | Question | Status |
|---|---|---|
<!-- | O1 | ... | Open | -->

## Edit log

<!-- When this document changed and what changed, newest last, one caveman line each:
     - **YYYY-MM-DD** — what changed, and why if it is not obvious. -->
