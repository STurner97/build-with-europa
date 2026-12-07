# Lite builds

A lite build (`format: 4`) is one piece of work through the same five phases and gates as any
build, in one folder, with no iterations, and with every check rated so the developer runs only
those that need them.

```
docs/development/<YYYY-MM-DD>.<branch>.<slug>/
  0-build.md  1-scope.md  2-design.md  3-code.md  4-review.md  5-publish.md
```

## Choosing it

The developer chooses at `europa new <slug> --lite`. **Recommend lite when the work is one feature
path in one area**: one screen or report and what feeds it, one fix with its tests, one server
patch. Recommend iterations when it has parts the developer would want to run and judge
separately, or touches several areas that could each go wrong. Give the reason, then ask.

`europa promote` makes it a build of iterations, in scope or design only: `1-scope.md` stays,
its rows gain an *Agreed* cell, and the design moves into the first iteration, where it chooses
`takes:` and gains a feature plan in place of its Checks. Once code starts, it stays lite. Details:
[dispatcher.md](dispatcher.md#promote-build---slug-slug).

## What is different

| | Build of iterations | Lite build |
|---|---|---|
| Requirements | Agreed row by row: *Agreed* column (C22) | Agreed as a whole at the scope's sign-off |
| A changed requirement | Row back to `proposed`, agreed again | Row rewritten; a dated edit-log line names the change and the developer's yes |
| Won't-have goes to | A later iteration, someone else's system, Dropped | Someone else's system or Dropped (C8) |
| Scope sections | Problems, Outcomes, Requirements, Won't-have, Iteration plan, Decisions, Research | Problem, Requirements, Won't-have, Decisions, Research |
| Design | Of what the iteration takes, with a feature plan | Of the whole scope, with a rated **Checks** table |
| Who checks | The developer, every check | Each check's rating decides |
| Final acceptance | The whole work, on the reviewed commit | Only what review changed |
| Coverage | C27 across iterations | Review's *Requirements met* (C24) |

## Rated checks

Design's **Checks**, code's **Acceptance**, review's **Final acceptance** and publish's
**Delivery test** share one shape; from code on they add *Result*:

```
| # | Check | Likelihood | Impact | Who | Result |
```

`#` is the requirement covered (`M1`) or a label (`R1` a review change, `L1` a live check).

**Likelihood** that it is wrong: **1** a test or command the agent runs proves it end to end, and
the change is small and isolated; **2** partly proven (a stubbed seam, or a screen the agent
cannot drive); **3** nothing the agent runs can reach it (live data, another team's system), or
the logic is new and complex, or the area has broken before.

**Impact** if it is wrong and nobody noticed: **1** wording, layout, one screen, easily undone;
**2** a figure or behaviour staff rely on; **3** data written or deleted, permissions and access,
welfare or safeguarding, anything reaching external parties, anything hard to undo.

| Likelihood ╲ Impact | 1 | 2 | 3 |
|---|---|---|---|
| **1** | 1 · Agent | 2 · Agent | 3 · **Developer** |
| **2** | 2 · Agent | 4 · **Developer** | 6 · **Developer** |
| **3** | 3 · Agent | 6 · **Developer** | 9 · **Developer** |

**High impact always goes to the developer; otherwise a score of 4 or more does.** `check` works
*Who* out from the ratings and refuses a row that disagrees (C31). Rate honestly: lowering a
rating to spare the developer a check is the one way this goes wrong. Unsure between two, take
the higher. The developer agrees the ratings at the design gate and can take any row at any time
(raise its rating to match, and say why in the edit log).

### Results

- **Developer row**: what the developer did and saw ("Opened the report for Media; totals match
  the register"). You drive; they do what needs a person.
- **Agent row**: you prove it with `europa evidence` and the result cites it ("Pass: see the
  evidence, `dotnet test` 42 passed").
- **Agent row without evidence**: `Not checked: risk accepted (score n)`. The developer accepts
  that risk at the gate of the phase that records it, where you name it and `signoff` lists it.

Never a placeholder: blank, `pending`, "Awaiting…", "not run" and "waits…" are refused (C31).

## Length

Each phase document aims for under **150 lines**, evidence not counted; real builds ran to
1,100–1,800 lines through what was written into them. Cut, in order: facts recorded elsewhere
(link instead), narrated history (the edit log holds it), prose a table already says. `check`
does not count lines; say at the gate when a document ran over, and why.
