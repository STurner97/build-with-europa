# Sign-off — the gate on every phase

Sign-off is not a phase. It is the gate on every phase, at both levels — the build's scope and
publish, and each iteration's design, code and review — and it belongs to the **developer**: the
build's owner, who signs every gate of their own build. Your job is to make the decision easy for
them and to refuse to cross the gate without it.

Run it at the end of each phase, when a state file reads `awaiting-signoff`, when the developer
says "looks good", "approved", "go ahead" or "sign it off", or when they ask what they need to
review. Use it instead of starting the next phase yourself.

## The sequence

**1. Validate before you ask.**

```
~/.claude/skills/europa/scripts/europa check
```

Fix everything it reports. Never hand the developer something to approve that fails its own
validator — it wastes their attention on problems a script already found. Remember what a green
`check` does not prove: that the documents are right.

**2. Mark the state honestly.** Set `status: awaiting-signoff` in the state file of the level the
phase belongs to — the iteration's `0-iteration.md` for design, code and review, the build's
`0-build.md` for scope and publish — and set its `next` to what *they* must do: "The developer
reviews the M4 split and the M8 tie-breaker", not "await review".

**3. Put the gate condition in front of them**, with the deliverable that satisfies it:

| Phase | Level | Deliverable | Gate |
|---|---|---|---|
| `1-scope` | Build | Problems, outcomes, the MoSCoW rows and the iteration plan | Developer agrees the scope, **Won't-have included** |
| `2-design` | Iteration | The design of what the iteration takes, and its feature plan | Developer approves, including any amendment to the scope |
| `3-code` | Iteration | **The accepted commit**, with every Must taken given an acceptance verdict | Developer accepts the iteration: tests passing, manual checks recorded, clean tree |
| `4-review` | Iteration | Documents true to the code, project docs current, next steps written | Developer passes the **final acceptance test** on the reviewed commit |
| `5-publish` | Build | The build delivered — a distributable, or a deployment gone live — or "nothing to publish yet" | Every requirement met (C27), and the developer install-tests or live-checks it; the build is tagged |

In an old flat build the phases are `1-requirements` (the MoSCoW list, Won't-have included) to
`5-publish`, all at the build's level.

In a **lite build** every phase is at the build's level, and three gates differ:

- **`1-scope`** — the developer agrees the requirements **as a whole**: put every row to them,
  then the Won't-have list. There is no row-by-row agreement to record.
- **`2-design`** — the developer approves the design **and the rating of every check**: which
  rows they will run, which you will.
- **`3-code`, `4-review`, `5-publish`** — besides the gate above, name every row recorded as
  `Not checked: risk accepted (score n)` in the phase's table. **Signing off accepts those
  risks**, so the developer must see them before they say yes; `signoff` lists them again once
  recorded. Review's final acceptance covers only what review changed.

Summarise what changed, name the decisions they might disagree with, list anything recorded as not
exercised or not proven, and state open questions as questions. **Ask rather than report.** A
sign-off given without understanding is worth nothing to either of you.

**4. Stop.** Do not continue. Do not start the next phase because the current one looks finished.
This is the single most important behaviour in the whole workflow, and the one an agent is most
likely to break.

**5. Record it, once they have actually said so.**

```
~/.claude/skills/europa/scripts/europa signoff [build]
```

It signs off whichever phase is in progress, at whichever level: the iteration's while the build
is iterating, the build's otherwise. It refuses on any `check` failure, records the phase in
`signed_off` and who signed it in `signed_off_by` (from `git config user.name`), and sets `next`.
If the signer is not the build's `owner:` it says so: ask whether the owner should be signing
instead. Entering the next phase is a separate, deliberate step.

What follows each sign-off:

- **`1-scope`** — the build starts iterating: `europa iteration new <slug>`. A lite build goes
  to `europa phase 2-design`.
- **`2-design`, `3-code`** — the next phase of the same iteration: `europa phase 3-code`,
  `europa phase 4-review`.
- **`4-review`** — the iteration is done and the build is free: the next iteration, or
  `europa phase 5-publish` once every requirement is met. A lite build goes to publish.
- **`5-publish`** — the build is complete.

**Then end the session.** Each phase runs in its own session on its own model. Run
`europa suggest`, give the developer the commit for the state files and index the sign-off
rewrote, make sure `next` says exactly where to start, and tell the developer the command
`europa signoff` printed — `claude --model sonnet` or `claude --model opus` — to open the next
phase fresh.

## What counts as sign-off

An explicit approval of *this* phase from the developer. Any of these counts:

- They say so — "signed off", "approved", "yes, sign it off".
- **They invoke `/europa signoff` themselves.** Running the command is the act. Confirm the
  phase in one line ("Signing off 3-code in 01-first: accepting `c8e1556`") and record it.

These do not count: "looks good" about one detail, approval of an earlier phase or another
iteration, or you deciding the work is finished. If you are unsure, ask plainly: "is that the
design signed off, or just that part?" Approval never carries forward from one phase to the next.

## The accepted commit

Signing off `3-code` records the commit at `HEAD` as `accepted:` in the iteration's state file —
the exact code the developer accepted. It refuses on a dirty working tree, because code nobody
can check out again was not really accepted. The developer commits.

The state file itself changes when the sign-off is recorded. The developer commits that change
afterwards; `accepted:` still names the accepted code.

## When they do not approve

Fold their changes in and ask again. If a change moves scope, it is a requirement change: amend
the row in `1-scope.md` (`1-requirements.md` in an old build) with the date and the reason, set
it back to `proposed`, and have the developer re-agree it. In a lite build, rewrite the row and
add a dated edit-log line naming the change and the developer's yes. A scope change that enters
through feedback is still a scope change.

If they are blocked on a question, record it as `O<n>` in the state file's open questions, put its
id in `blocked_on`, set `status: blocked`, and make `next` name the question. `europa phase`
refuses to advance a blocked build, which is the point.

## Commits and the clean tree

Code, review and publish are signed off against a commit, so their sign-offs refuse a dirty
tree and record nothing. Ask the developer to commit, then run it again. The agent does not
commit. After every sign-off, ask the developer to commit the state files and index it rewrote.

## Completing a build

The sign-off of `5-publish` completes the build and creates the tag `build/<name>` — and, for each
adopted build, signs off its publish, records `published_by:` and tags it too. There are no
version tags. When the brief records a `main` branch and this is not it, it says so; tags belong
on the commit that went live, so ask before going on. Tell the developer the tags and the push
command `signoff` printed: `git push` alone sends no tags. Pushing them, and making a GitHub
Release from one, are the developer's acts; a tag is not a Release.
