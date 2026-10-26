# Version __VERSION__

<!-- The builds that go live together, and the one go-live they share. Written by
     `pipeline version __VERSION__`; the members list is generated, the rest is yours. -->

## Members

<!-- pipeline:members -->
<!-- /pipeline:members -->

## Go-live checklist

<!-- One checklist for the whole version, drawn from every member's design and review: the
     commit, configuration steps, data steps, in the order they run, and the rollback of each.
     Do not write it until `pipeline version __VERSION__` reports the precheck clean. -->

## What was delivered

<!-- Done with the project's own publish step (pipeline project publish), never one invented
     here. distribute: what was produced, where it is, its checksum. deploy: the commit that
     went live, to which environment, when, and who put it there. -->

## Release notes

<!-- For the people who will use it: what they can now do, what changed, what is known not to
     work. Drawn from the member builds. -->

## Also in this commit

<!-- Unfinished builds that are in the commit going live but are not members. One row each, with
     the reason it can go live (a flag keeps it off, it adds nothing users can reach). The agent
     may draft the reason and write Agreed as proposed; only the developer's yes makes it a
     date. A build that cannot go live is taken out of the commit instead. -->

| Build | Phase in the commit | Why it can go live | Agreed |
|---|---|---|---|

## Rolling back

<!-- How to take the whole version back: redeploy the previous commit, withdraw the version, and
     undo each data step. -->

## Edit log

<!-- When this document changed and what changed, newest last, one caveman line each:
     - **YYYY-MM-DD** — what changed, and why if it is not obvious.
     check requires at least one dated entry before the joint sign-off. -->
