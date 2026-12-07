# Phase 5 — Publish

Deliver the build to its users, once, when every iteration is through: the way the project's
brief says it delivers — a distributable people install, or a deployment that goes live. Uses
the project's own publish step (run by the agent, or done by hand by the developer when the brief
says `manual:`), writes one go-live checklist and the release notes, and proves the delivered
build with an install test or a live check. Completes the build and tags it. Model: **sonnet**.

In an **old flat build** publish delivers that build alone, from its own `5-publish.md`, after its
own review — unless it was adopted, in which case it goes live with the build that adopted it.

In a **lite build** publish follows its own review, and the review's *Requirements met* is the
whole account of coverage: there is no C27 and no *What goes out*. The go-live checklist, the
release notes and the way back are drawn from the build's own design and review. Every **Delivery
test** row is rated like any check ([../reference/lite.md](../reference/lite.md#rated-checks)):
a live check you can reach and prove with quoted evidence may be an agent row, and what needs the
developer's eyes on the live service, or touches live data, is theirs. Each requirement review
owes to publish has a row keyed by its id (C25). Aim for under 150 lines, evidence not counted.

## Coverage first

Publish starts only when every iteration has passed review (or was abandoned) **and every M, S
and C in `1-scope.md` is met** by an iteration that passed review, with a passing *Now* verdict
in its *Requirements met* (C27):

```
~/.claude/skills/europa/scripts/europa phase 5-publish
```

It refuses, and names each unmet requirement, until that holds. A requirement left unmet is met
by another iteration, or leaves the scope by amendment into Won't-have, agreed by the developer.
`--force` is recorded and is for the developer to choose; publish's sign-off still needs coverage.

A fresh session reads the build's state file, `1-scope.md`, and every iteration's `4-review.md`
— *Requirements met* and *Next steps* — and their `2-design.md` for the data and configuration
steps going live will need.

## What publishing means here

```
~/.claude/skills/europa/scripts/europa project delivery
```

| `delivery` | Publishing means | Proved by |
|---|---|---|
| **`distribute`** | Packaging something people install: an archive, an installer, a package. Putting it in front of the public is the developer's act, outside the workflow | An **install test** |
| **`deploy`** | Putting the build live on the service its users reach | A **live check** |
| **`none`** | Nothing to deliver yet | — |

A dash in the brief with a publish command recorded means `distribute`. If the brief records
neither and the project could deliver, ask the developer which it is and record `delivery` in
`docs/project.md`.

There are no versions: a build goes out as itself and is tagged `build/<name>`.

## Who runs the publish step

```
~/.claude/skills/europa/scripts/europa project publish
```

- **A command** — run it. Never invent one.
- **`manual: …`** — the developer does it, by hand, and no one else: the agent may have no way to
  reach the place it goes, and must not try. Prepare everything the developer needs, wait for
  them to say it is done, then verify.
- **Nothing recorded, and the project could deliver** — ask the developer what publishing means
  here and who does it, and record it in `docs/project.md`: a command, or `manual: <who does
  what>`.
- **Nothing to deliver yet** — record that in `5-publish.md` with the reason, and go to the gate.

## What goes out

Fill in *What goes out* in `5-publish.md`: one row per iteration, and per adopted build, with
what it took and the review that passed it. This is what the release notes and the go-live
checklist are drawn from.

## Distribute: build it, then install it as a user would

Run the publish command. Record what was produced, where, and its checksum, under **What was
delivered**, with `europa evidence` so the output is quoted rather than remembered.

Then the **install test**, under **Delivery test**: the developer installs the distributable
fresh, the way a user would, **following its install notes**, and runs it. You drive everything
you can; they do what needs a person. A distributable that only works from the source tree has
not been published.

A shortcut — a deploy script instead of the notes, an install over a previous one instead of a
clean one — is not the user's path. Use one only with the developer's agreement, and record the
row as `Pass with a limit`, saying what was not exercised.

## Deploy: go live, then check it live

1. **Merged first.** When the brief records a `main` branch, the build goes live from it: confirm
   the build's branch is merged by the team's own process before anything else. Tags belong on
   the commit that went live.
2. **One go-live checklist** for the whole build, drawn from every iteration's design and review:
   the commit going live, any configuration to change, every data or schema step and the order
   they run in across iterations, and the rollback for each. A data step needs its own way back.
3. **Go live.** Run the publish command — or, for `manual:`, hand the developer the checklist and
   stop until they say it is done. Never deploy around them.
4. **The live check**, under **Delivery test**: the build as its users reach it, on the live
   service. Drive what you can reach; for what you cannot, tell the developer exactly what to do
   and what to look for, and record what they saw.
5. **Record what went live**, under **What was delivered**: the commit, the environment, when,
   and who put it there.

## Release notes, and the way back

Write **release notes** for the people who use it, not for developers: what they can do now, what
changed, what is known not to work. Draw them from every iteration — its acceptance tables and
known issues. For a deployed service they are change notes for its users and the people who
support them.

Every requirement an iteration's review owes to publish gets a **Delivery test** row naming its
id, with a real result (C25). For an adopted build, cite it as `<id>/<requirement>` —
`ST261021.teacher-dashboard.01/M1` — since every old build has its own M1.

Record under **Rolling back** how to take it back if it proves wrong: withdraw the distributable,
or redeploy the previous commit and undo every data step, in reverse order.

## Adopted builds

Old flat builds that passed review can go live with a new build instead of on their own (D13):

```
~/.claude/skills/europa/scripts/europa iteration adopt <old build>... [build]
```

Adopt after the scope is signed off and before publish. Name each old build by its folder or its
id. Each counts as an iteration that passed review; its folder stays where it is. For coverage,
each scope requirement it met cites it as `<id>/<requirement>`, and its own review's *Now*
verdict is what counts. Its review's owed rows need delivery-test rows citing it the same way.
An adopted build no longer counts as in progress when commands pick a build; `status` shows it
as adopted.

Signing off this build's publish signs off each adopted build's `5-publish` too, records
`published_by:` in its state file, and tags it `build/<its name>`. That is the one change ever
made to an old build's files: new progress, not a rewrite, because it really did go live then.

## The gate, and the tags

```
~/.claude/skills/europa/scripts/europa check
```

Run `europa suggest` and give the developer the commit, set `status: awaiting-signoff` in the
build's state file, and put the release notes and delivery test results to the developer. Then
follow [../actions/signoff.md](../actions/signoff.md): the sign-off completes the build, tags it
`build/<name>` (and every adopted build), and prints the push command. Tell the developer the tags
and that command. Run `europa suggest` again for the state files it rewrites.
