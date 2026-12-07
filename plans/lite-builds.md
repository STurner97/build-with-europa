# Plan — lite builds (stage 9 of builds-and-iterations)

Status: **signed off 2026-12-07.** Stages 1–5 done; stage 6's trial passed, release waits on
the developer.

## Why

Most real builds have been one iteration's worth of work: every teacher-dashboard build, the
BIPS PHP patch, the SystemsWeb page framework. A build made of iterations would give each of
them a build folder, one iteration folder and a coverage rule with nothing to cover. Lite
builds keep the process and drop the layer they do not need, and cut the hurdles that real
builds show cost the most for the least:

- **Document volume.** Standard builds ran to 1,100–1,800 lines of phase documents each.
- **Re-agreement churn.** 2–17 requirement amendments per build, each set back to `proposed`
  and agreed again row by row.
- **Developer checks.** The developer runs every acceptance, final-acceptance and live check,
  whatever the risk, and accepts the work twice: in code, and again in review.

The old `size: small` (everything in `0-build.md`) is not the model: the one build that used
it kept all five gates in one 474-line file, and stalled at its development gate.

## Decisions

| # | Decision | Agreed |
|---|---|---|
| L1 | **Every phase and gate is kept**: `1-scope`, `2-design`, `3-code`, `4-review`, `5-publish`, each signed off by the developer. Scope stays separate from design, so the requirements are agreed before tokens are spent researching and designing them | 2026-12-07 |
| L2 | **No iteration layer.** One folder, `<date>.<branch>.<slug>/`, holding `0-build.md` and the five phase documents under the same names a build made of iterations uses | 2026-12-07 |
| L3 | **Requirements are agreed as a whole** at scope sign-off: no Agreed column, no C22. A later change is a dated edit-log line naming the change and the developer's yes; no row goes back to `proposed` | 2026-12-07 |
| L4 | **The developer chooses lite** at `europa new <slug> --lite`; the agent recommends it when the work is one feature path in one area. A lite build can be **promoted** to a build made of iterations (`europa promote`): `1-scope.md` stays, the design, code and review documents move into `01-<slug>/`. Promotion is possible only during scope and design; once code starts, the build stays lite. Never demoted | 2026-12-07 |
| L5 | **Final acceptance covers only what review changed.** The developer accepts the working build at the code gate, and does not accept it again in review. Review's final acceptance has a row only for each change review made, rated (L9) like any other check; a build review did not change has none | 2026-12-07 |
| L6 | **Checks are risk-assessed.** Every acceptance, final-acceptance and live check is rated (L9). A check the rating gives the agent is verified by the agent, with a test or command quoted as evidence, and needs no developer. The rest go to the developer. The developer agrees the ratings at the design gate, and can ask to check any row. **Lite builds only**: builds made of iterations keep every check with the developer | 2026-12-07 |
| L7 | **Shorter templates.** The sections that only matter across iterations or at scale are left out | 2026-12-07 |
| L8 | Lite builds take the next format number, `format: 4`, so every earlier build keeps its rules | 2026-12-07 |
| L9 | **The rating** (below): each check is rated for likelihood and impact, 1 to 3. High impact always goes to the developer; otherwise a score of 4 or more does. `check` derives who checks from the two ratings. An agent row is closed with quoted evidence, or recorded as a risk accepted by the developer at its gate | 2026-12-07 |

## The rating (L9)

A standard risk matrix: each check is rated for **likelihood** and **impact**, 1 to 3, and its
score is the two multiplied. The score decides who checks it. `check` works the score out from
the two ratings, so the agent never writes who checks by hand.

**Likelihood** — how likely the thing the check covers is wrong:

- **1, Low**: a test or a command the agent runs proves it end to end, and the change is small
  and isolated.
- **2, Medium**: partly proven: the tests stub a seam, or it shows only in a browser or a screen
  the agent cannot drive.
- **3, High**: nothing the agent runs can reach it — live data, another team's system, a place
  the agent cannot reach — or the logic is new and complex, or this area has broken before.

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

**The line: High impact always goes to the developer; otherwise a score of 4 or more does.** So
the agent takes scores 1 to 3 where the impact is Low or Medium: what is unlikely to be wrong,
and what may well be wrong but would not matter much.

Each check row records its likelihood and impact. An agent row is still checked: by the agent,
with its evidence quoted. **When the agent cannot produce evidence for an agent row**, the row is
recorded as `Not checked: risk accepted (score n)`. The developer accepts that risk at the gate
the row is signed off at, where it is listed. The developer agrees the ratings at the design gate, where the checks
are first planned, and can move any row to themselves at any time.

## The lite templates (L7)

The templates are already short (57–87 lines each). Real builds ran to 1,100–1,800 lines because
of what was written into them, so the templates change in two ways: fewer sections, and a length
the agent writes to.

| Document | Keeps | Leaves out, or merges |
|---|---|---|
| `0-build.md` | As in any build | — |
| `1-scope.md` | **Problem** (with why now) · **Requirements**: Must, Should, Could, as `\| # \| Requirement \| Accepted by \|` (L3: no Agreed column) · **Won't have** · **Decisions** · **Research for the design** · Edit log | *Outcomes* (the problem and the requirements say it for one piece of work) · *Iteration plan* |
| `2-design.md` | **Research**, with evidence · **The design**, one section with sub-headings only where needed · **How each requirement is met** (C9) · **Checks**: every check planned, rated (L9): `\| # \| Check \| Covers \| Likelihood \| Impact \| Who \|` · **Push-back on the scope** · Edit log · Evidence | *Feature plan* (one feature path) · *Manual checks* (now rows of *Checks*) · *What this retires* (a line in the design) · the four fixed design sub-headings |
| `3-code.md` | **Acceptance**: the design's checks with their results, and who checked (C17) · **Feedback and triage** · **How it works** · **Known issues** · Edit log · Evidence | *Stack and tooling* (`europa project`) · *Features* · *Manual checks* (merged into *Acceptance*) |
| `4-review.md` | **Documents brought up to date**: the build's own and the project's, as one table · **Issues found in review** · **Requirements met** (C24) · **Final acceptance**: only rows for changes review made (L5), rated (L9) · **Next steps** · Edit log · Evidence | *Deployment* (only when the project has a deploy step; the agent adds it then) · *Documents checked against reality* (merged) · *What this retired* |
| `5-publish.md` | **What was delivered** · **Release notes** · **Delivery test**, rated (L9) · **Rolling back** · Edit log · Evidence | *What goes out* (there is only one piece of work) |

**A length to write to.** Each lite phase document aims for under 150 lines, evidence blocks
not counted. A phase file says so, and says what to cut first: restated facts (link instead),
narrated history (the edit log has it), and prose a table already holds. `check` does not count
lines; the agent keeps to it, and says at the gate when a document ran over and why.

## Order of work

Each stage ends with the full test suite passing, old builds unchanged on the three repo copies
(as in stage 8 of builds-and-iterations), and the developer's commit before the next starts.

1. **Layout and state (L2, L8).** `format: 4`; `europa new <slug> --lite`; a lite build is read
   as one folder with five phases, never as a build made of iterations; `status`, `index` and
   navigation show it as lite.
2. **Phases and sign-off.** The five phases and gates in one folder (L1), sign-off at the build
   level, `--reopen` as in an old flat build.
3. **Checks (L3, L5, L6, L9).** No Agreed column and no C22; agreement as a whole. The rated
   checks: every check row in design, code, review and publish has a likelihood and an impact;
   `check` derives who checks and refuses an agent row with neither evidence nor an accepted
   risk, and a developer row without a real result. Final acceptance has rows only for review's
   changes. Each new check is tested.
4. **Templates and phase files (L7).** The lite templates; each phase file gains what differs in
   a lite build, the risk rating, and the 150-line aim; the router says when to recommend lite.
5. **Promotion (L4).** `europa promote`, refused once code has started: `1-scope.md` stays, the
   design moves into `01-<slug>/` with a new `0-iteration.md`, and the build becomes `format: 3`.
6. **Trial and release.** An end-to-end lite build on a repo copy, a promotion trial, then the
   old-build comparison once more. **Release to other developers after this stage.**

## Edit log

- **2026-12-07** — drafted. L1, L3, L4 agreed by the developer: every gate kept, scope
  before design; agreement as a whole; developer chooses lite, promotion only.
- **2026-12-07** — L4: promotion only during scope and design. L6 agreed, lite builds only.
  L9 rating grid written out for review.
- **2026-12-07** — L9 reworked as a likelihood × impact matrix, at the developer's request.
- **2026-12-07** — L9 agreed: High impact always to the developer, else score 4+; an agent row
  with no possible evidence is a risk the developer accepts at its gate.
- **2026-12-07** — L7 drafted: sections per lite template, 150-line aim per document.
- **2026-12-07** — L2 agreed. L5 renamed: final acceptance covers only what review changed.
- **2026-12-07** — L5, L7, L8 agreed. Order of work added; plan awaits sign-off.
- **2026-12-07** — Stage 1 done (L2, L8). `format: 4` and `europa new <slug> --lite`: one
  folder, phases `1-scope` to `5-publish`, the lite gates; `--small` points at `--lite`.
  `model.phases(fm)` gives each one-folder build its own phase list; `has_iterations` excludes
  format 4. `status` (row "(lite)", no format-upgrade note, the five documents), `index` (row,
  *Scope* line, by-phase links) and navigation ("Lite build · Phase n of 5") show it. `check`
  holds it to its own state, sign-off order, documents, edit logs, questions, links, brief and
  tag; the content checks are stage 3's. `format` and `iteration adopt` refuse a lite build.
  `candidates` now reads finished lite builds and builds made of iterations too (it read only old
  flat builds). Old builds unchanged on the three copies. 255 tests.
- **2026-12-07** — Stage 2 done (L1). `phase` and `signoff` take a lite build through all five
  phases and gates at the build's own level, from the build's own phase list and gates: `1-scope`
  to `5-publish`, the model printed at each, code signed off against a clean tree with its
  accepted commit, `--reopen` as in an old build, the tag at publish. The lite phase templates
  (L7's sections) were written in this stage, since `phase` makes the documents; stage 4 keeps
  the phase files and the router. Every rated-check table has one shape:
  `| # | Check | Likelihood | Impact | Who |`, plus `Result` from code on. Old builds unchanged on
  the three copies. 262 tests.

- **2026-12-07** — Stage 3 done (L3, L5, L6, L9). `check` reads what each phase document of a
  lite build says, once the build has reached it. Scope: C7 and C8 as before, and C8 refuses a
  Won't-have that waits for a later iteration (a lite build has none); no C22. Design: C9 and
  C10 as before, and the new C31 on the Checks table: every Must has a row, likelihood and impact
  are 1 to 3, and Who is the one the rating gives (`who_checks`). Code: C17 (a row for each Must)
  and C31 on the results: a pending result ("Awaiting…", "not run", "waits…") is refused, a
  Developer row needs a real result, an Agent row cites its quoted evidence or reads
  `Not checked: risk accepted (score n)` with n its score. Review: C20 (rated rows when review
  fixed anything, else "None: review changed nothing.", and Next steps), C24 over every M, S and
  C. Publish: C25 (each owed row has a rated delivery row). `signoff` names the risks accepted in
  the phase it signs off. The stricter "pending" test applies to builds made of iterations too
  (C17, C20, C24, C25, C27), at the developer's request; none exists in a real repo yet. Old flat
  builds keep their own test (D12), and "Owed to publish" stays any text but a dash. Old builds
  unchanged on the three copies. 274 tests.
- **2026-12-07** — Stage 4 done (L4, L5, L6, L7, L9). New `europa/reference/lite.md` holds what
  a lite build is and when to recommend it, how it differs, the rating grid and the result
  rules, and the 150-line aim with what to cut first; everything else links to it rather than
  repeating it. The router describes lite builds and recommends lite for one feature path in
  one area (the "not built yet" lines are gone); `new --lite` is in its command table. Each
  phase file has a short "In a lite build" paragraph, code gains *Accept in a lite build*, and
  signoff names the three gates that differ, including the risks accepted. The dispatcher
  reference documents C31, the lite checks and the stricter result test. The lite templates
  were written in stage 2. The status line above was stale since the plan's sign-off; fixed.
- **2026-12-07** — Stage 5 done (L4). `europa promote [build] [--slug <slug>]` makes a lite
  build one made of iterations, during scope or design only. "Code has started" is read from
  the phase, the sign-offs, `accepted:`, and whether `3-code.md` exists, since a reopen to
  design leaves no other trace. `1-scope.md` stays and gains an Agreed column — `with the scope`
  when it was signed off (agreed as a whole, no per-row date), else `proposed` — and an empty
  Iteration plan; lite prompts still present word for word become the full template's. In
  design, `2-design.md` moves to `01-<slug>/` with a new `0-iteration.md` and an empty `takes:`;
  a signed-off design is unsigned, to be approved again as the iteration's. Dated lines in each
  edit log and in the build's *what changed*. Documented in dispatcher.md, the router and
  lite.md. Old builds unchanged on the three copies. 279 tests.
- **2026-12-07** — Stage 6 trial, on a copy of BIPS. A lite build (remove three stray debug
  pages) ran every phase and gate. The developer was asked for 2 checks (login and a company,
  in code and live); the agent checked 4 with quoted evidence; 1 live check was recorded as a
  risk accepted, listed at the publish sign-off. Documents ran 48–78 lines each, prompts
  included. The design's evidence caught a wrong first claim ("nothing references the pages":
  the packager's self-test does, on a fixed older commit, so it is unaffected). Promotion
  trialled in design (through the iteration's design sign-off into code) and in scope (rows
  `proposed`, C22 until agreed, then `iteration new`); refused after code and for a build that
  is not lite. Old builds unchanged on the three copies; 279 tests. Two frictions found, both
  older than lite and in every kind of build: with several builds in progress, the bare
  `next: europa phase …` that `new` and `signoff` print fails until the build is named; and
  `evidence` takes no build argument, though the "several builds" error says to name one.
- **2026-12-07** — Both trial frictions fixed, at the developer's request: the next command
  `new`, `signoff` and `iteration adopt` print names the build whenever a bare one would not find
  it (`layout.build_arg`), and `evidence --build <build> <command>` names the build, as the
  "several builds" error now says. Old builds' `next:` line gains the build name in repos with
  several in progress; wording only. 281 tests.
