---
name: pipeline-signoff
description: The sign-off gate for every phase of a pipeline build — run it at the end of each phase, five times per build. Use when a phase's work looks finished, when a build's state file reads awaiting-signoff, or when the developer says "looks good", "approved", "go ahead", "sign it off", or asks what they need to review. Verifies the gate condition, runs the validator, records the developer's approval and advances. Use instead of starting the next phase yourself.
---

# Sign-off — the gate on every phase

Sign-off is not a phase. It is the gate on all five, and it belongs to the **developer** — the
build's owner, who signs every gate of their own build. Your job
is to make the decision easy for them and to refuse to cross the gate without it.

**Load the `pipeline` skill first if you have not.**

## The sequence

**1. Validate before you ask.**

```
~/.claude/skills/pipeline/scripts/pipeline check
```

Fix everything it reports. Never hand the developer something to approve that fails its own
validator — it wastes their attention on problems a script already found. Remember what a green
`check` does not prove: that the documents are right.

**2. Mark the state honestly.** Set `status: awaiting-signoff`, and set `next` to what *they* must
do: "The developer reviews the M4 split and the M8 tie-breaker", not "await review".

**3. Put the gate condition in front of them**, with the deliverable that satisfies it:

| Phase | Deliverable | Gate |
|---|---|---|
| `1-requirements` | The MoSCoW list | Developer agrees it, **Won't-have included** |
| `2-design` | The design and its feature plan | Developer approves, including any revised MoSCoW |
| `3-development` | **The accepted commit**, with every Must's acceptance verdict | Developer accepts the build: tests passing, manual checks recorded, clean tree |
| `4-review` | Documents true to the build, project docs current, next steps written | Developer passes the **final acceptance test** on the reviewed commit |
| `5-publish` | The build delivered — a distributable at a version and stage, or a deployment gone live — or "nothing to publish yet" | Developer install-tests or live-checks it; the build is tagged |

Summarise what changed, name the decisions they might disagree with, list anything recorded as not
exercised or not proven, and state open questions as questions. **Ask rather than report.** A
sign-off given without understanding is worth nothing to either of you.

**4. Stop.** Do not continue. Do not start the next phase because the current one looks finished.
This is the single most important behaviour in the whole workflow, and the one an agent is most
likely to break.

**5. Record it, once they have actually said so.**

```
~/.claude/skills/pipeline/scripts/pipeline signoff
```

This refuses on any `check` failure, records the phase in `signed_off` and who signed it in
`signed_off_by` (from `git config user.name`), and sets `next` to the phase that follows. If the
signer is not the build's `owner:` it says so: ask whether the owner should be signing instead.
Entering the next phase is a separate, deliberate step: `pipeline phase <name>`.

**Then end the session.** Each phase runs in its own session on its own model (see `pipeline`,
*Models per phase*). Run `pipeline suggest`, give the developer the commit for the state file and index the sign-off
rewrote, make sure `next` says exactly where
to start, and tell the developer the command `pipeline signoff` printed —
`claude --model sonnet` or `claude --model opus` — to open the next phase fresh.

## What counts as sign-off

An explicit approval of *this* phase from the developer. Any of these counts:

- They say so — "signed off", "approved", "yes, sign it off".
- **They invoke `/pipeline-signoff` themselves.** Running the command is the act. Confirm the
  phase in one line ("Signing off 3-development: accepting `c8e1556`") and record it.

These do not count: "looks good" about one detail, approval of an earlier phase, or you deciding
the work is finished. If you are unsure, ask plainly: "is that the design signed off, or just that
part?" Approval never carries forward from one phase to the next.

## The accepted commit

Signing off `3-development` records the commit at `HEAD` as `accepted:` in the state file — the
exact code the developer accepted. It refuses on a dirty working tree, because code nobody can
check out again was not really accepted. The developer commits.

It is deliberately not called a beta. Alpha, beta and full are stages of a released version, and a
version can contain several builds; a build accepted while the project is still in alpha is not a
beta of anything.

The state file itself changes when the sign-off is recorded. The developer commits that change
afterwards; `accepted:` still names the accepted code.

## When they do not approve

Fold their changes in and ask again. If a change moves scope, it is a requirement change: amend
the row in `1-requirements.md` with the date and the reason, and have the developer re-agree it.
A scope change that enters through feedback is still a scope change.

If they are blocked on a question, record it as `O<n>` in the state file's open questions, put its
id in `blocked_on`, set `status: blocked`, and make `next` name the question. `pipeline phase`
refuses to advance a blocked build, which is the point.

## Commits and the clean tree

Development, review and publish are signed off against a commit, so their sign-offs refuse a dirty
tree and record nothing. Ask the developer to commit, then run it again. The agent does not commit. After every
sign-off, ask the developer to commit the state file and index it rewrote.

## Completing a build

The fifth sign-off, of `5-publish`, completes the build and creates the tag `build/<id>.<slug>`,
plus `v<version>` when a version was recorded (not for `version: none`). When the brief records a
`main` branch and this is not it, it says so; tags belong on the commit that went live, so ask
before going on. Tell the developer the tags and the push command `signoff` printed: `git push`
alone sends no tags. Pushing them, and making a GitHub Release from the version tag, are the
developer's acts; a tag is not a Release.

Builds that went live together in one version are signed off together, once the developer has
judged every member's live check: `pipeline signoff --version <v>`. A member's own `5-publish`
sign-off is refused, because it would tag the version before the rest went live.
