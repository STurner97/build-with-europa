# Sign-off: the gate on every phase

Sign-off is not a phase. It is the gate at the end of each one, and it belongs to the developer
who owns the build. Your job is to make the decision easy and to refuse to cross the gate
without it. Use it at the end of a phase, when a state file reads `awaiting-signoff`, or when
the developer says "looks good", "approved", "go ahead" or "sign it off".

## The sequence

**1. Validate.** `europa check`, and fix everything it reports. Never ask the developer to
approve something that fails its own validator.

**2. Commit.** Run `europa suggest` and give the developer the commits, `<what changed>` filled
in. Code, review and publish are signed off against a commit, so their sign-off refuses a dirty
tree; by then nothing should be left to commit. Look at `git status` first: run-time output
(data stores, caches, test output, bytecode) belongs in `.gitignore`, not a commit.

**3. Mark the state.** Set `status: awaiting-signoff` in the state file of the phase's level:
the iteration's for design, code and review; the build's for scope, publish, and every phase of
a lite or old flat build. Set `next` to what the developer must do: "the developer reviews the
M4 split and the M8 tie-breaker", not "await review".

**4. Put the gate to them**, as the phase file's *The gate* section describes. Summarise what
changed; name the decisions that shaped the work, the reasoning and the alternative not taken,
so the developer ends the phase able to change the build; list anything not exercised or not
proven, every row recorded as `Not checked: risk accepted (score n)` (signing off accepts those
risks), and any document that ran past its length aim. Ask open questions as questions. A
sign-off given without understanding is worth nothing.

**5. Stop.** Do not start the next phase because this one looks finished. This is the
behaviour an agent is most likely to break.

**6. Record it, once they have said so.**

```
~/.claude/skills/europa/scripts/europa signoff [build]
```

It signs off the phase in progress at whichever level, refuses on any `check` failure, records
who signed (`signed_off_by`, from `git config user.name`) and sets `next`. If the signer is not
the build's `owner:` it says so: ask whether the owner should sign instead. Signing off `3-code`
records `HEAD` as `accepted:`, the exact code the developer accepted. In a lite build it lists
the risks accepted.

**7. End the session.** Run `europa suggest` for the state files and index the sign-off
rewrote, make sure `next` says exactly where to start, and tell the developer the model command
`signoff` printed for the next phase. Entering the next phase is a separate, deliberate step:

| Signed off | Next |
|---|---|
| `1-scope` | `europa iteration new <slug>`; a lite build, `europa phase 2-design` |
| `2-design`, `3-code` | `europa phase 3-code`, `europa phase 4-review` |
| `4-review` | The next iteration, or `europa phase 5-publish` once every requirement is met; a lite build, publish |
| `5-publish` | The build is complete |

## What counts as sign-off

An explicit approval of *this* phase: "signed off", "approved", "yes, sign it off", or the
developer running `/europa signoff` themselves (confirm the phase in one line, e.g. "Signing off
3-code in 01-first: accepting `c8e1556`", and record it). Not "looks good" about one detail, not
approval of another phase or iteration, and never your own judgement that the work is done. If
unsure, ask: "is that the design signed off, or just that part?" Approval never carries forward.

## When they do not approve

Fold their changes in and ask again. A change that moves scope is an amendment to the row in
`1-scope.md` (`1-requirements.md` in an old build), as [the scope phase](../phases/scope.md)
describes, however it arrived.

If they are blocked on a question, record it as `O<n>` in the state file's open questions, name
it in `blocked_on`, set `status: blocked`, and make `next` name the question. `europa phase`
refuses to advance a blocked build.

## Completing a build

The `5-publish` sign-off completes the build and tags it `build/<name>`, and each adopted build
too (signing off its publish and recording `published_by:`). When the brief records a `main`
branch and this is not it, it says so: tags belong on the commit that went live, so ask before
going on. Tell the developer the tags and the push command it printed: `git push` alone sends no
tags. Pushing, and making a GitHub Release from a tag, are the developer's acts.
