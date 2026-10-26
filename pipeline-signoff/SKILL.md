---
name: pipeline-signoff
description: The sign-off gate for every pipeline step — a build's requirements, design, development (UAT) and review; a version's approval for go-live; a version going live; a small version's single sign-off. Use when a step's work looks finished, when a state file reads awaiting-signoff, or when the developer says "looks good", "approved", "go ahead", "sign it off", or asks what they need to review. Makes the gate unmistakable, records the developer's approval, and stops.
---

# Sign-off — the gate on every step

Sign-off is not a step. It is the gate on all of them, and it belongs to the **developer**. Your
job is to make the decision easy and unmistakable, and to refuse to cross the gate without it.

**Load the `pipeline` skill first if you have not.**

## The sequence

**1. Validate before you ask.** `pipeline check`. Fix everything it reports; never hand the
developer something that fails its own validator. A green check proves the bookkeeping, not that
the documents are right.

**2. Mark the state.** `status: awaiting-signoff` in the state file (`0-build.md`, or `version.md`
for publish, live and small), and `next` saying what *they* must do. Run `pipeline check` again:
clean and awaiting, it prints the 🚦 banner.

**3. Put the gate in front of them — the same shape every time:**

```
<the 🚦 banner from pipeline check, verbatim>

### What you're signing off
- [document](link) — what it holds, one line each; every document of the deliverable, and every
  document changed in this step

### Decisions you might disagree with
- the decision, the reasoning, the alternative not taken

### Not proven yet
- anything not exercised, or proven only with a limit

### Questions for you
- open questions, as questions
```

Leave a heading out only when it is genuinely empty, and say "none". **Ask rather than report.**

**4. Stop.** Do not continue. Do not start the next step because this one looks finished. This is
the single most important behaviour in the workflow, and the one an agent is most likely to break.

**5. Record it, once they have actually said so.** `pipeline signoff` (or `pipeline signoff
<version>`). It refuses on any check failure and records who signed, from git. Quote its ✅ banner
verbatim: it names what was signed, at which commit, and the next slash command and model.

**6. Then end the session.** Run `pipeline suggest`, give the developer the commit for the state
file the sign-off rewrote, and tell them to start the next step fresh with the command in the
banner.

## The gates

| Gate | The developer approves | Signed against |
|---|---|---|
| Requirements | The build's MoSCoW list, **Won't-have read aloud** | — |
| Design | The design, its feature plan, any push-back | — |
| Development | Every feature, accepted by them through UAT | — |
| Review | The reviewed build, committed; final acceptance passed | The reviewed commit (`accepted:`) |
| Publish | The version going live: checklist, release notes, live checks, precheck clean | The approved commit (`approved:`) |
| Live | Every live check's result; what went live | The commit where it went live (tag `v<name>`) |
| Small | Requirements met by UAT, and the go-live written | The approved commit |

## What counts as sign-off

An explicit approval of *this* gate: "signed off", "approved", "yes, sign it off", or the
developer invoking `/pipeline-signoff` themselves. Not "looks good" about one detail, not
approval of an earlier gate, not you deciding it is finished. If unsure, ask: "is that the design
signed off, or just that part?" Approval never carries forward.

## When they do not approve

Fold their changes in and ask again. A change that moves scope is a requirement change: amend the
row in place with "(amended YYYY-MM-DD)", set Agreed back to `proposed`, put the old wording in the
edit log, and have them re-agree it. If they are blocked on a question, record it as `O<n>`, name
it in `blocked_on`, and set `status: blocked`.

## Clean trees

Review, publish and a small version's sign-off are signed against a commit, so they refuse a
dirty tree and record nothing. Give the developer the commits from `pipeline suggest`; they
commit; run it again. The agent never commits.
