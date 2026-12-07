# Research — evidence, not assertion

Establish facts with evidence instead of asserting them. Follow this whenever a decision depends
on how a system you do not control actually behaves — a library, binary, API, platform, data
format or another team's service — above all in design, and in code and review whenever such a
claim comes up. Also when a claim about such a system has been made without proof, or when a
design has no evidence block. Nobody types `/europa research`: the phases send you here.

Agents assert confidently and wrongly. The difference between a design that holds and one that
collapses in code is almost always a fact nobody checked.

**Any claim about a system you do not control must quote the command and output that prove it.**

## The method

**1. Turn the topic into a question with a yes or no.** "Caching" cannot be researched. "Does
the API return a new ETag when an unchanged record is saved again?" can, and so can "Is the
autosave interval read fresh each time, or cached at startup?" If you cannot phrase it as
something an output would settle, it is a design question for the developer, not research.

**2. Decide what output would settle it** before running anything. This stops you collecting
whatever is easy and calling it evidence.

**3. Capture it:**

```
~/.claude/skills/europa/scripts/europa evidence <command>
```

The command runs from the repository root and its output is appended verbatim to the current phase
document — the in-progress iteration's, while the build is iterating — under `## Evidence`. Never
retype output from memory, and never summarise it into a claim without the block it rests on.

**4. State the finding next to the evidence**, in one or two sentences: what the output means and
what it settles. Evidence with no interpretation makes the reader do your work; interpretation with
no evidence is the thing this method exists to prevent.

## Failures are evidence

`evidence` records a non-zero exit status deliberately. A command that failed tells you something,
and **an agent quietly retrying until something passes is the behaviour this guards against**. If
you ran five variations, the one that worked is not the whole story — the ones that did not are
often the finding.

## What to research

Driven by the research list in `1-scope.md` (`1-requirements.md` in an old build), and whatever
the requirements an iteration takes depend on. Typically:

- **Does the thing we are assuming exist, exist?** Inspect the actual binary, schema, endpoint or
  type — not the documentation about it.
- **Does it behave the way the docs say?** Especially for anything read at startup versus read per
  use, cached versus live, or documented as deprecated.
- **What does the real data look like?** Shape, size, edge cases, what is actually null.
- **What does it cost?** Time, memory, disk, rate limits — when a requirement depends on it.
- **What breaks if it is absent?** The failure mode matters as much as the happy path.

## When research contradicts a requirement

Say so openly in the design's push-back section, with a revised MoSCoW priority. Do not quietly
design around it. The developer re-prioritises, and the change is an amendment to the scope; you
do not decide it.

This is also where the biggest wins live: research that shows a requirement is unnecessary, or that
existing code can be deleted, is worth more than research that confirms a plan.

## Where it lands

Evidence goes in the document of the phase you are in — usually the iteration's `2-design.md`,
under `## Part 1 — Research`. `check` requires at least one evidence block in a design (C10),
which is what keeps this rule from being optional.

For questions you cannot settle, record an `O<n>` open question in the state file rather than
guessing, and name it in `blocked_on` if it blocks the phase.
