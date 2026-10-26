# Build __ID__ — Phase 4: Review

<!-- pipeline:nav -->
<!-- /pipeline:nav -->

## Deployment

<!-- To a test or staging environment, with the project's own deploy step (pipeline project
     deploy), if it has one; a manual: step is the developer's, and the agent verifies it. What
     went where, and how to roll it back. Final acceptance runs here. Going live is the
     version's, once every build in it is reviewed. -->

## Documents checked against reality

<!-- Every phase document, confirmed to match what was actually built. Where it did not, what was
     corrected. -->

| Document | Matches | Corrected |
|---|---|---|

## Requirements met

<!-- Every Must, Should and Could from 1-requirements.md, and whether the build as reviewed meets
     it. At development: the verdict from 3-development.md's acceptance table ("Not built" for a
     Should or Could left out). Now: the verdict after review's fixes, real only. Owed to go-live:
     anything only the live build can prove; the version's Live checks table must carry a row
     for it, named <NN>/<id> (e.g. 01/M3). A dash when nothing is owed. check reads this table. -->

| # | Requirement | At development | Now | Owed to go-live |
|---|---|---|---|---|

## Existing documentation brought up to date

<!-- Every document in the project that the build made untrue -- README, docs/, the brief, code
     comments that describe behaviour -- and what changed in each. The build's own documents are
     rewritten into current-state form here too, so the next reader is not reading a log. -->

| Document | What was out of date | Fixed |
|---|---|---|

## Issues found in review

<!-- Every defect the review turned up, documented whatever its fate. Size: small (fixed here, test
     first, with the developer's yes), bigger (back to development with phase --reopen), or out of
     scope (a new build, via the Won't-have list). The agent recommends; the developer decides. -->

| Issue | Evidence | Size | Outcome |
|---|---|---|---|

## Commits

<!-- Review is where the build is committed. The agent runs `pipeline suggest` and lists the
     commits it suggested; the developer makes them. The sign-off pins the reviewed commit as
     accepted. -->

## Final acceptance

<!-- The last user acceptance test, on the reviewed commit: the developer runs the build as it
     now stands -- including any fix made in review -- and judges it. The agent drives every
     command; the developer does what needs a person. Real verdicts only; check rejects blanks
     and "not yet run". -->

| # | Check | How | Result |
|---|---|---|---|

## What this build retired

<!-- Actually removed, as opposed to what the design proposed removing. -->

## Next steps

<!-- What comes next, and why: another build in this version (from its open scope), or publish
     if the version is complete -- the developer decides. Then the deferred Won't-have items,
     issues sent to a new build, and anything the review showed is missing. check requires this
     section. -->

## Edit log

<!-- When this document changed and what changed, newest last, one caveman line each:
     - **YYYY-MM-DD** — what changed, and why if it is not obvious.
     check requires at least one dated entry before sign-off. -->

## Evidence
