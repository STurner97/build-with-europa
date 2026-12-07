# Lite builds

A lite build is one piece of work taken through the same five phases and gates as any build —
scope, design, code, review, publish, each signed off by the developer — in one folder, with no
iterations. It drops the layer a single piece of work does not need, and the checks that cost
the developer most for least. Its state file reads `format: 4`. The plan that made it:
`~/.claude/skills/plans/lite-builds.md`.

```
docs/development/<YYYY-MM-DD>.<branch>.<slug>/
  0-build.md  1-scope.md  2-design.md  3-code.md  4-review.md  5-publish.md
```

## Choosing it

The developer chooses, when the build is made: `europa new <slug> --lite`. **Recommend lite
when the work is one feature path in one area**: one screen or report and what feeds it, one
fix with its tests, one patch to a server. Recommend a build made of iterations when the work
has parts the developer would want to run and judge separately, or touches several areas that
could each go wrong on their own. Give the recommendation and the reason, then ask.

A lite build can become a build made of iterations with `europa promote`, during scope or
design only: `1-scope.md` stays, and the design moves into the first iteration's folder. Once
code starts, the build stays lite. A build is never demoted. After promoting, the build follows
the rules of a build made of iterations: the scope's rows carry an *Agreed* cell, and the moved
design chooses what the first iteration `takes:` and gains a feature plan in place of its rated
Checks. What the command changes: [dispatcher.md](dispatcher.md#promote-build---slug-slug).

## What is different

| | A build made of iterations | A lite build |
|---|---|---|
| Layout | Build folder, and an `NN-slug/` folder per iteration | One folder |
| Requirements | Agreed row by row: an *Agreed* column, `proposed` until the developer's yes (C22) | **Agreed as a whole** when the scope is signed off: no *Agreed* column |
| A changed requirement | The row goes back to `proposed` and is agreed again | The row is rewritten, and `1-scope.md`'s edit log gets a dated line naming the change and the developer's yes |
| Won't-have destinations | A later iteration, someone else's system, or Dropped | Someone else's system, or Dropped. There is no later iteration: work that needs one means promoting (C8) |
| Scope sections | Problems, Outcomes, Requirements, Won't-have, Iteration plan, Decisions, Research | Problem, Requirements, Won't-have, Decisions, Research for the design |
| Design | Of what the iteration `takes:`, with a feature plan | Of every requirement in the scope, with no feature plan, and a rated **Checks** table |
| Who checks | The developer, every check | Decided by each check's rating: see below |
| Final acceptance | The developer runs it on the reviewed commit | Only for what review changed: the developer accepted the working build at the code gate |
| Coverage | C27: every requirement met by an iteration that passed review | Review's *Requirements met* is the whole account (C24) |

## Rated checks

Every check in a lite build is rated, in the design's **Checks**, code's **Acceptance**,
review's **Final acceptance** and publish's **Delivery test**. All four tables have one shape;
from code on, they add a *Result*:

```
| # | Check | Likelihood | Impact | Who | Result |
```

The `#` is the requirement the check covers (`M1`), or a label of its own (`R1` for a review
change, `L1` for a live check). Each row is rated twice, 1 to 3:

**Likelihood** — how likely the thing it checks is wrong:

- **1, Low**: a test or a command the agent runs proves it end to end, and the change is small
  and isolated.
- **2, Medium**: partly proven: the tests stub a seam, or it shows only in a browser or a screen
  the agent cannot drive.
- **3, High**: nothing the agent runs can reach it — live data, another team's system — or the
  logic is new and complex, or this area has broken before.

**Impact** — what goes wrong if it is wrong and nobody noticed:

- **1, Low**: wording, layout, one screen, easily undone.
- **2, Medium**: a figure or a behaviour staff rely on.
- **3, High**: data written or deleted, permissions and access, welfare or safeguarding, anything
  that reaches external parties, anything hard to undo.

| Likelihood ╲ Impact | 1 Low | 2 Medium | 3 High |
|---|---|---|---|
| **1 Low** | 1 · Agent | 2 · Agent | 3 · **Developer** |
| **2 Medium** | 2 · Agent | 4 · **Developer** | 6 · **Developer** |
| **3 High** | 3 · Agent | 6 · **Developer** | 9 · **Developer** |

**High impact always goes to the developer; otherwise a score of 4 or more does.** Write *Who*
from the grid; `check` works it out from the two ratings and refuses a row that disagrees
(C31). Rate honestly: a rating lowered to save the developer a check is the one way this goes
wrong. When unsure between two ratings, take the higher.

The developer agrees the ratings at the design gate, and can move any row to themselves at any
time — raise its rating to match, and say why in the edit log.

### Results

- **A Developer row** records what the developer did and saw: "Opened the report for Media;
  totals match the register". You drive everything; they do the part that needs a person.
- **An Agent row** is checked by you. Run the test or command with `europa evidence` so its
  output is quoted in the document, and write a result that cites it: "Pass: see the evidence,
  `dotnet test` 42 passed".
- **An Agent row you cannot produce evidence for** is recorded as
  `Not checked: risk accepted (score n)`, with n its score. It is not quietly passed: the
  developer accepts that risk at the gate of the phase that records it, where you name it and
  `signoff` lists it.

A result is never a placeholder: blank, `pending`, "Awaiting…", "not run" and "waits…" are
refused (C31), as in a build made of iterations.

## Length

Each lite phase document aims for under **150 lines**, evidence blocks not counted. Real builds
ran to 1,100–1,800 lines because of what was written into them, not because of the templates.
When a document runs long, cut in this order:

1. **Restated facts** — a fact recorded elsewhere gets a link, not a second copy.
2. **Narrated history** — the edit log holds it, one dated line each.
3. **Prose a table already holds** — the rows say it.

`check` does not count lines. Keep to it, and say at the gate when a document ran over and why.
