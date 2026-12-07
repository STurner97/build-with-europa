# Research: evidence, not assertion

Follow this whenever a decision depends on how a system you do not control behaves (a library,
binary, API, platform, data format, another team's service): above all in design, and whenever
such a claim comes up in code or review. Agents assert confidently and wrongly; a design that
collapses in code almost always rests on a fact nobody checked.

**Every claim about a system you do not control quotes the command and output that prove it.**

## The method

1. **Make the topic a yes-or-no question.** Not "caching" but "does the API return a new ETag
   when an unchanged record is saved again?" If no output could settle it, it is a design
   question for the developer.
2. **Decide what output would settle it** before running anything, so you do not collect
   whatever is easy and call it evidence.
3. **Capture it:** `~/.claude/skills/europa/scripts/europa evidence <command>` runs it from the
   repository root and appends the command and its verbatim output under `## Evidence` in the
   current phase document. Never retype output, and filter inside the command so the filter is
   quoted too.
4. **State the finding next to it** in a sentence or two: what the output means and what it
   settles.

**Failures are evidence.** `evidence` records a non-zero exit. If you ran five variations, the
ones that failed are often the finding; never retry quietly until something passes.

## What to look for

- Does the thing we assume exists actually exist? Inspect the binary, schema, endpoint or type,
  not its documentation.
- Does it behave as documented, above all read at startup or per use, cached or live?
- What does the real data look like: shape, size, edge cases, what is actually null?
- What does it cost, when a requirement depends on it: time, memory, rate limits?
- What breaks when it is absent?

Research that shows a requirement is unnecessary, or code can be deleted, is worth more than
research that confirms a plan. When research contradicts a requirement, say so in the design's
push-back with a revised MoSCoW; the developer decides. A question you cannot settle is an `O<n>`
in the state file, named in `blocked_on` if it blocks the phase.
