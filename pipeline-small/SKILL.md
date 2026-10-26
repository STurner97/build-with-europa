---
name: pipeline-small
description: A small version from start to approval in one Sonnet session — one bounded change in one file, docs/development/<version>/version.md, with its requirements agreed in conversation, built test first, accepted by the developer through UAT, and approved for go-live with a single sign-off. Use when the version's type is small, or when the developer asks for a quick, small or minimal pipeline change. Keeps token use as low as possible.
model: sonnet
---

# Small version

**Load the `pipeline` skill first if you have not.** Then `pipeline status`. No version yet:
`pipeline version new <name> --small`, after the developer names it.

Everything lives in the version's `version.md`. Keep it short: a small version's point is that it
costs little. Read only the code the change touches and the brief's facts you need
(`pipeline project test`).

## 1. Requirements, agreed in conversation

Ask what the change is and how the developer will know it works. Write the Must rows (usually one
to three) with *Accepted by*, and the date in *Agreed* once they say yes. A Won't-have row for
anything raised and set aside. No gate here: their yes in the conversation is the agreement.

Anything that turns out to need design, or several features, is not small: say so, and suggest a
standard version instead.

## 2. Build it, test first

The project's test command, never one you invent. Brief *Development notes*: what changed and
where, and anything that looks wrong but is deliberate. Protect the developer's data: anything
that deletes or overwrites runs on throwaway data.

## 3. UAT

The developer runs the change; you drive every command and tell them exactly what to do and look
for. Record a real verdict per Must in *User acceptance testing*.

## 4. Go-live, written

*Go-live checklist* (what to merge, what to publish, any data step and its way back), *Release
notes* (a line or two), *Live checks* (what to look at once live, result `waits for go-live`),
*Rolling back*, and a dated edit-log line.

## 5. The single sign-off

Run `pipeline suggest`, give the developer the commits, and wait until they have committed. Set
`status: awaiting-signoff`, run `pipeline check`, and put the gate to them as `pipeline-signoff`
describes, banner first. On their yes: `pipeline signoff`. It approves the version at that commit.

Then the developer commits the approval, merges it (`pipeline version show` prints the command)
and goes live by hand. After that: `/pipeline-live`.
