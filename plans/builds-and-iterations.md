# Plan: builds made of iterations

Agreed with Scott on 7 December 2026. Implement it by editing the skills directly, never through a
Europa build (building versions through Pipeline itself is why the 26 October attempt was
reverted). Agree each stage with Scott before starting it. **Do not release this change until
lite builds are designed** (see *Not in this plan*). Release means giving it to other developers.
Working on it in Scott's live `~/.claude/skills` is fine, as long as every stage starts from a
commit that can be rolled back to.

## Why

- Several builds that go live together had no shared home. The 8 teacher-dashboard builds sat
  at `5-publish` for weeks, each waiting for the same go-live. They also caused the "several
  builds in progress" error, and signing them off needed a hand-written script.
- Version numbers were never used: all 14 builds across Jupiter, BIPS and SystemsWeb record
  `version: none`, and no project distributes a package.
- A build had no scope above its own requirements, so nothing limited how far a body of work
  could grow.

## Decisions

| # | Decision |
|---|---|
| D1 | A **build** is the body of work that goes live together. It holds one or more **iterations**. |
| D2 | The build owns the **scope**: the problems it solves, the outcomes it must reach, and the MoSCoW requirements. The developer signs the scope off. |
| D3 | Adding or changing a requirement after sign-off is a recorded decision. Use the existing rule: amend the row, set it back to `proposed`, and the developer agrees it again. Scope cannot grow through an iteration. |
| D4 | Each iteration takes a set of the build's requirements and runs design, code and review. Which requirements an iteration takes can change freely while work goes on. Every scoped requirement must be met by some iteration before publish. |
| D5 | **Publish happens once per build.** It is refused until every iteration has passed review and every Must is met by an iteration. |
| D6 | Several builds can be in progress at once. Inside one build, **only one iteration is in progress** at a time. An iteration stops being in progress when its review is signed off. |
| D7 | Version numbers, the word "version", `stage`, `VERSIONS.md` and `v<version>` tags are removed. |
| D8 | Build folder: `<date>.<branch>.<slug>`, for example `2026-10-07.teacher-dashboard.deep-insights`. No initials and no counter. `new` refuses a name that already exists. The developer is recorded in `owner:`. |
| D9 | Iteration folder: `<NN>-<slug>` inside the build, for example `01-slt-oversight`. |
| D10 | Phases are numbered in the order the whole process runs. The build has `1-scope` and `5-publish`. Each iteration has `2-design`, `3-code` and `4-review`. |
| D11 | **Single-iteration builds are not supported yet.** They will become **lite** builds, a smaller process with fewer hurdles, designed separately. |
| D12 | Old flat builds (phases 1 to 5 in one folder) are never moved or rewritten. The dispatcher keeps reading them exactly as it does today. |
| D13 | The 8 teacher-dashboard builds parked at publish are **adopted** by a new build as its iterations. Their folders stay where they are, and they go live through the new build's single publish. |
| D14 | The 11 skills merge into **one `europa` skill**. Its `SKILL.md` is the router and the shared rules. Each phase and action is a file the router reads when it is needed. The developer calls it as `/europa`, or `/europa <phase or action>`, for example `/europa signoff`. |
| D15 | **Each build stands alone: no build decides the scope of another.** A Won't-have row waits for a later iteration of this build (it comes back in by amending the scope), goes to someone else's system, or is Dropped. It never goes to a later build. Old flat builds keep their later-build destinations (D12). |

## Layout

```
docs/development/
  2026-10-07.teacher-dashboard.deep-insights/   the build
    0-build.md        state: phase, status, sign-offs, current iteration, next
    1-scope.md        problems, outcomes, MoSCoW, Won't-have, iteration plan; signed off
    5-publish.md      one go-live checklist, release notes, live checks; signed off
    01-slt-oversight/                           an iteration
      0-iteration.md  state: phase, status, step, requirements it takes, sign-offs, accepted
      2-design.md
      3-code.md
      4-review.md
    02-qi-data-layer/
      ...
  ST261021.teacher-dashboard.01.slt-oversight/  an old flat build: unchanged (D12)
```

## The flow

| Level | Phase | Document | Gate — the developer passes it | Model |
|---|---|---|---|---|
| Build | `1-scope` | `1-scope.md` | Agrees the scope: problems, outcomes, MoSCoW, Won't-have | opus |
| Iteration | `2-design` | `2-design.md` | Approves the design for the requirements this iteration takes | opus |
| Iteration | `3-code` | `3-code.md` | Accepts the iteration: its requirements accepted, tests passing, clean tree | sonnet |
| Iteration | `4-review` | `4-review.md` | Final acceptance passed, documents true, next steps written | opus |
| Build | `5-publish` | `5-publish.md` | Confirms the build is live and works | sonnet |

- After `1-scope` is signed off, the build is **iterating**. `europa iteration new <slug>` starts
  the next iteration. That command is refused while another iteration in the same build is in
  progress (D6).
- `3-code` keeps its write, verify and accept steps and the `step:` line.
- `--reopen` works inside an iteration as it does today. Reopening `1-scope` happens only to
  change the scope's framing (problems, outcomes). A changed requirement uses D3 and needs no
  reopen.
- `5-publish` can start once every iteration has signed off `4-review` (or was abandoned) and the
  coverage rule below holds.

## Scope document (`1-scope.md`)

The current `1-requirements.md`, refocused:

1. **Problems** — what is wrong now, for whom, and the evidence for it.
2. **Outcomes** — what is true for people when the build is live. Each outcome is tied to the
   requirements that deliver it.
3. **Requirements** — MoSCoW rows with *Accepted by* and *Agreed* columns, as today (C22).
4. **Won't-have** — as today, with destinations, but never another build (D15).
5. **Iteration plan** — which requirements each planned iteration takes. **Not part of the
   sign-off**: it is edited freely as the work goes on (D4).
6. **Research topics** for the first design.

## State files

`0-build.md` (build): `build`, `phase` (`1-scope`, `iterating` or `5-publish`), `status`,
`owner`, `format`, `signed_off` (`1-scope`, `5-publish`), `signed_off_by`, `iteration` (the
folder of the one in progress, or blank), `gate`, `next`, `blocked_on`, `adopted` (D13 only),
`updated`.

`0-iteration.md` (iteration): `iteration`, `phase` (`2-design`, `3-code`, `4-review`), `status`,
`step` (in `3-code` only), `takes` (requirement ids, for example `M1, M2, S3`), `signed_off`,
`signed_off_by`, `accepted`, `reopened`, `forced`, `gate`, `next`, `blocked_on`, `updated`.

Open questions (`O<n>`) stay in the state file that raises them. An iteration may reference the
build's open questions.

## Coverage rule

Run by `check`, and by `signoff` for `5-publish`:

- Every Must in `1-scope.md` is in the `takes` of at least one iteration whose `4-review` is
  signed off, and has a real verdict in that iteration's **Requirements met** table.
- Every Should and Could is met the same way, or moved to the Won't-have list with a
  destination. Nothing is left without an owner.
- An iteration's `takes` lists only ids that exist in `1-scope.md`. A requirement that is not
  in the scope cannot be built.

## Dispatcher changes

| Command | Change |
|---|---|
| `new <slug> [--title]` | Creates a build: `<date>.<branch>.<slug>/0-build.md` and the brief if missing. Refuses a name that exists |
| `iteration new <slug> [build]` | **New.** Creates `<NN>-<slug>/0-iteration.md` and sets the build's `iteration:`. Refuses before `1-scope` is signed off, or while another iteration is in progress |
| `iteration adopt <old-build>… [build]` | **New, for D13.** Records old flat builds in `adopted:`. They count as iterations whose review is signed off. Their folders are not moved |
| `phase <name> [build] [--reopen]` | Build phases act on the build. Iteration phases act on the build's in-progress iteration |
| `signoff [build]` | Signs off whichever level is current. `5-publish` runs the coverage rule and closes any adopted builds |
| `status [build]` | One row per build, showing the in-progress iteration and its phase and step (`01-slt-oversight 3-code/verify`). Old flat builds as today |
| `check [build]`, `evidence`, `next`, `suggest`, `index`, `candidates` | Iteration-aware: the phase document comes from the build, or from its in-progress iteration |
| `abandon [build] [--iteration <NN>]` | Abandon a whole build, or one iteration. An abandoned iteration's `takes` must move to another iteration or to Won't-have |
| `format` | Kept for old builds only |
| `id` | Previews the new folder name |

**Choosing the build.** The build is taken from the current directory, or from the only build in
progress. When several are in progress, the error names them **and shows the syntax**
(`europa status <build>`). This fixes the most common error from the session review.

**Removed:** `version:`, `stage:`, `NO_VERSION`, `STAGES`, `VERSIONS.md` generation,
`reference/versioning.md`, C21, C23 and `v<version>` tags. Old builds' `version: none` lines are
read and ignored. Publish tags the build `build/<folder>`.

### Checks

| Code | Level |
|---|---|
| C1–C4, C11, C14, C15, C19, C26 | Both |
| C5, C6, C12 | Both: each level against its own phases |
| C7, C8, C22 | Build: `1-scope.md` |
| C9, C10 | Iteration: its design mentions every id in `takes` and holds evidence |
| C16, C17, C18 | Iteration, from `3-code` |
| C20, C24 | Iteration, in `4-review`; C24 covers its `takes`, not the whole scope |
| C25 | Build, in `5-publish`: every requirement any iteration's review owes to publish has a live-check row |
| C13 | Build: a complete build has its tag |
| **C27 (new)** | Build: the coverage rule |
| **C28 (new)** | Build: at most one iteration in progress, and `iteration:` names it |
| **C29 (new)** | Iteration: every id in `takes` exists in `1-scope.md` |
| **C30 (new, stage 5)** | Build: every adopted build is an old flat build, review signed off, not abandoned, adopted once; an old build's `published_by` names the build that adopted it |

## Skills (D14)

One skill, `~/.claude/skills/europa/`:

```
europa/
  SKILL.md          the router: terms, the flow, choosing the build, shared rules, the dispatcher
  phases/
    scope.md        was europa-requirements
    design.md       was europa-design
    code.md         was europa-code
    review.md       was europa-review
    publish.md      was europa-publish
  actions/
    signoff.md      was europa-signoff
    abandon.md      was europa-abandon
    docs.md         was europa-docs
    init.md         was europa-init
  reference/
    research.md     was europa-research: a method used inside phases, not an action
    ...             the existing reference files, as today
  scripts/  templates/  hooks/    as today
```

**Why.** The 11 descriptions (about 6,200 characters) sit in the context of every session in
every project, and each phase loaded two skills (the router, then the phase skill). One
description of about 900 characters replaces them, and one load is enough.

**How the router picks a file.** An argument names it: `/europa code` reads `phases/code.md`, and
`/europa signoff` reads `actions/signoff.md`. With no argument, the router runs `europa status`
and reads the file for the current phase of the build in question. The router tells the agent to
read the file **before doing any work** in that phase. The router's description carries the
trigger phrases the separate skills had ("sign it off", "looks good", "scrap this build", "where
were we").

There is no `/europa research`. The phase files send the agent to `reference/research.md`
whenever a claim needs proof.

**What is lost.** Per-phase `model:` pinning: one skill holds one `model:`, and the router sets
none. The model is chosen when the developer starts each phase's session (one session per phase).
`europa phase` and `europa signoff` already print the model to use, and the router repeats it.

| File | Change, beyond the move |
|---|---|
| `SKILL.md` | New terms (build, iteration, phase, lite), the flow table, choosing the build, one iteration at a time, how to pick the file |
| `phases/scope.md` | Problems and outcomes first, then MoSCoW. Suggests how to split the work into iterations. Records amendments under D3 |
| `phases/design.md`, `phases/code.md`, `phases/review.md` | Work on the in-progress iteration and its `takes`. Review's *Requirements met* covers `takes`. Review lists what it owes to the build's publish |
| `phases/publish.md` | Build-level. One go-live checklist drawn from every iteration's design and review, release notes, and live checks. Coverage rule first. No version numbers |
| `actions/signoff.md` | Gates for both levels, and the coverage rule at publish |
| `actions/abandon.md` | Abandon a build or one iteration |
| `actions/docs.md`, `actions/init.md` | New layout, new templates, no versions |
| `reference/research.md` | Moved, not invoked directly: nobody types `/europa research`. The router's shared rules and `phases/design.md`, `code.md` and `review.md` point to it whenever a claim about a system the developer does not control needs proof. Otherwise unchanged |

Every "Load the `europa` skill first" line goes, and every reference to `europa-<name>` becomes
`/europa <name>`. The dispatcher's printed hints (for example "run: europa-docs project") change
the same way.

**Templates:** `0-build.md`, `1-scope.md` and `5-publish.md` for the build; `0-iteration.md`,
`2-design.md`, `3-code.md` and `4-review.md` for each iteration. The old templates stay for
`format` on old builds.

## Compatibility (D12)

- A build's `format:` decides how it is read: it records the version of Europa's rules the build
  was made under. Formats 1 and 2 (or no `format:`) are **old flat builds**; format 3 is a build
  made of iterations. Every later change to how a build is laid out or checked, lite builds
  included, takes the next number, so each build keeps being read by the rules it was made under.
  A build whose state file cannot be read is treated as flat, and `check` reports it (C1). The
  folder name is only a name. (Decided during stage 1, at Scott's suggestion, instead of looking
  for phase documents or reading the name.) Every command treats it exactly as today, including the
  `3-development` and `pipeline:` handling.
- New flat builds cannot be created (D11): `new` always makes a build with iterations.
- An old flat build is never converted. It is either finished as it is, or adopted.
- Test on copies of Jupiter, BIPS and SystemsWeb, as for the rename: `check` and `status` must
  give the same results for every old build, and `index` must not change any old build's
  documents.

## Adopting the teacher-dashboard builds (D13)

1. `europa new teacher-dashboard` on the `teacher-dashboard` branch. Write `1-scope.md`: the
   problems and outcomes of the whole dashboard work. Each requirement names the adopted build
   and requirement that met it, for example `ST261021…/M3`. Sign it off.
2. `europa iteration adopt` the 8 builds. They count as iterations whose review is signed off.
   Their own review documents supply verdicts for the coverage rule.
3. One `5-publish.md` for the whole build, with the combined go-live checklist that today lives
   in ST261118's `5-publish.md`.
4. Signing off publish also signs off `5-publish` in each adopted build's state file, pointing to
   the new build. **This is the one change made to old builds' files.** It is new progress, not a
   rewrite: those builds really do go live at that moment.

**Found in stage 8 (2026-12-07):** seven of the eight builds went live on their own on
2026-12-01 and signed off their own publish; so did No More Marking. Only `ST261124` (review
signed off) and `ST261201` (a ninth build, in publish) are still open. A build that signed off its
own publish is now refused by `iteration adopt` and C30: it is live already, and adopting it would
ask its live checks again. Scott's decision (2026-12-07): the two open builds finish on their
own, as old flat builds. Nothing in Jupiter is adopted; adoption stays for builds that need it.

No More Marking (`ST261103`) is also parked at publish but is not teacher-dashboard work. It
finishes on its own, as an old flat build.

## Order of work

Each stage ends with the full test suite passing and Scott's agreement before the next starts.

1. **Layout and state.** Build and iteration folders, `0-build.md`, `0-iteration.md`, ids
   (D8, D9), old flat build detection, and choosing the build.
2. **Phases and sign-off** at both levels: `phase`, `signoff`, `iteration new`, one iteration at
   a time, `--reopen` inside an iteration.
3. **Checks:** split C1–C26 by level, and add C27–C29.
4. **Publish at the build level** and removal of versions (D7).
5. **Abandon and adopt:** `abandon --iteration` and `iteration adopt`.
6. **Status, index and navigation:** builds with their iterations; nav between a build and its
   iterations.
7. **Templates and skills:** merge the 11 skills into one (D14), then rewrite each phase and
   action file (carrying D15 into the guidance on deferring work), then the router. Remove the old skill folders in the same change, so no session
   sees both.
8. **Real-data check** on copies of the three repos (see *Compatibility*).
9. **Lite builds**, designed and agreed separately. **Release only after this.**

## Not in this plan

- **Lite builds** (D11). Smaller in scope with fewer hurdles. To be designed separately, before
  release.
- The smaller improvements from the session review: plain-English questions, a Waived verdict,
  less re-agreement churn, `test: manual:`, asd-ste100 for documents written for others, evidence
  that names its environment, and committing when asked.

## Edit log

- **2026-12-07** — Written after agreeing D1–D13 with Scott.
- **2026-12-07** — D14 added: merge the skills into one `europa` skill.
- **2026-12-07** — Research moved from `actions/` to `reference/research.md`: it is a method used
  inside phases, not an action the developer asks for.
- **2026-12-07** — Signed off by Scott. Implementation starts at stage 1.
- **2026-12-07** — Stage 1 done: build and iteration names, `layout` paths to iterations, both
  state templates, `new` making builds of iterations (`--small` refused until lite), `id`,
  `status` showing the iteration in progress, `check` validating both levels' state files, and
  the error for several builds naming the syntax. `phase`, `signoff`, `evidence`, `abandon` and
  `format` refuse a build of iterations until their stage. Old flat builds: `check`, `status` and
  `index` identical on copies of Jupiter, BIPS and SystemsWeb. 190 tests.
- **2026-12-07** — Stage 1 changed: a build's kind comes from its `format:`, not its folder
  name (see *Compatibility*). 192 tests.
- **2026-12-07** — Stage 2 done: `phase` and `signoff` at both levels, `iteration new`, one
  iteration at a time (also when reopening), `--reopen` inside an iteration (from publish too,
  which sends the build back to iterating), `phase 1-scope --reopen` pausing the iteration, and
  `phase --iteration <name>`. Beyond the stage's list: `evidence` and `next` follow the iteration
  in progress, and `signoff --phase <name>` no longer reads the phase as the build (an old bug).
  Interim templates: `build/1-scope.md` written for real (problems, outcomes, requirements,
  Won't-have, iteration plan); `iteration/2-design.md`, `3-code.md`, `4-review.md` and
  `build/5-publish.md` are copies of the flat ones until stages 4 and 7. Navigation for builds of
  iterations is skipped until stage 6. C16 still reads the build's phase (stage 3). 207 tests.
- **2026-12-07** — Stage 3 done: checks split by level as in *Checks*, iteration messages
  prefixed with the iteration's name. C27 (coverage) is checked in `5-publish` and is
  gate-only; `phase 5-publish` also refuses while the scope is not all met (`--force` is
  recorded, but publish's sign-off still needs coverage). A verdict starting "Fail" or "Not"
  meets nothing. C28 and C29 always hold, mid-phase too. Choices made on the way: an iteration's
  design is checked (C9, C10) only in design or once design is signed, so an iteration forced past
  design is not; C16 counts as building once any iteration is in `3-code` or later; an iteration
  may cite its own open questions and the build's (C11); the Stop hook reads the iteration's
  status while the build is iterating. Old flat builds: `check`, `status`, every
  `status <build>` and `index` identical on copies of Jupiter, BIPS and SystemsWeb. 223 tests.
- **2026-12-07** — D15 added at the developer's request: no build decides another's scope, so a
  Won't-have never goes to a later build. Enforced now under C8 for builds made of iterations
  (a destination naming "build" or a build's name fails); `build/1-scope.md` says so. Stage 7
  carries it into the skills: the requirements, code, review and init guidance that sends
  deferred work "to a later build" or "into the next build's requirements", and review's Next
  steps, which today says what the next build should be. 225 tests.
- **2026-12-07** — Stage 4 done. Publish at the build level was mostly built in stages 2 and 3
  (entry, sign-off and the `build/<name>` tag; C25, C27); this stage wrote `build/5-publish.md`
  for it (*What goes out*, one row per iteration; no Version section). Versions removed (D7):
  C21, C23, `v<version>` tags, `VERSIONS.md` generation, `STAGES`, `NO_VERSION` and
  `reference/versioning.md`; the Version sections of the design and publish templates, flat ones
  included, so an old build entering a phase gets no version table either. An old build's
  `version:`/`stage:` lines are read and ignored; a build of iterations that has one fails C1.
  A `VERSIONS.md` already in a repo is left alone, since old build documents link to it (Jupiter
  has ten such links). Version guidance removed from the skills now rather than in stage 7, so no
  session is told to plan a version a check would then refuse; the dispatcher reference gains
  C27–C29. Old flat builds: `check`, `status` and every `status <build>` identical on copies of
  Jupiter, BIPS and SystemsWeb, `format` unchanged; `index` differs only in no longer rewriting
  Jupiter's `VERSIONS.md`. 218 tests (versions' tests replaced by tests that they are gone).
- **2026-12-07** — Stage 5 done. `iteration adopt <old build>... [build]` (folder name or id)
  records old flat builds in `adopted:`; refused before scope sign-off, in publish, and for a
  build already adopted elsewhere. How adopted builds count, settled here: the scope cites what
  each met as `<id>/<requirement>`, and C27 accepts the citation when that build's own review
  gives a passing *Now* verdict; what an adopted review owes to publish needs a delivery-test row
  citing `<id>/<requirement>` (C25), since ids repeat across builds. Publish's sign-off signs off
  each adopted build's `5-publish`, records `published_by:` and tags it; such a build is not held
  to its own `5-publish.md` (it may have none, like ST261124). New C30 checks adoption from both
  sides. `abandon` handles builds of iterations: the whole build (its iteration in progress is
  abandoned with it), or `--iteration <name|NN>`, rolling back from when the iteration began and
  freeing the build. Trial on a copy of Jupiter: all 8 teacher-dashboard builds adopt cleanly,
  and in publish their reviews owe 42 live checks to cite. Old flat builds: `check` and `status`
  identical on all three copies. 237 tests.
- **2026-12-07** — Stage 6 done. Navigation in every document of a build made of iterations:
  build, iteration and "Phase n of 5", status at that level, and links to the scope, the
  neighbouring phases (design back to the scope, review on to publish), the iteration and build
  state files, the iterations, the adopted builds and the index; a link appears only once its
  document exists. An abandoned iteration's navigation is written a last time by `abandon` and
  then left. The index puts a row for each iteration under its build, a *Scope* line and the
  iterations' documents in *By phase*, and drops the *Requirements* line when no old build is
  left. An old build adopted by an unfinished build shows as `adopted`, going live with it, in
  the index and `status`, lists under the adopter's `status <build>`, and no longer counts as in
  progress when a command picks the build. `status` already showed the iteration in progress
  (stage 1). Old flat builds: `check`, `status`, every `status <build>` and `index` identical on
  all three copies (apart from stage 4's `VERSIONS.md`). 244 tests.
- **2026-12-07** — Stage 7 done (D14, D15). The eleven skills are one: `europa/SKILL.md` is the
  router and shared rules, with `phases/` (scope, design, code, review, publish), `actions/`
  (signoff, abandon, docs, init) and `reference/research.md`, asked for as `/europa <name>`. Every
  phase and action file rewritten for builds of iterations: scope plans iterations without signing
  them, design chooses `takes`, code and review work over `takes`, publish starts from coverage
  and closes adopted builds. D15 carried through: a Won't-have goes to a later iteration, someone
  else's system or Dropped; review's issues and next steps stay inside the build; init splits a new
  project into the first build's iterations and leaves the rest in the brief. Iteration templates
  rewritten (scope, takes, iteration wording; checked headings kept). Dispatcher hints say
  `/europa docs project`. `state-file.md` documents the iteration keys; `migration.md` records
  the merge. Old flat builds identical on all three copies (apart from stage 4's
  `VERSIONS.md`); end-to-end nested run passes. 244 tests.
- **2026-12-07** — Stage 8 done. Fresh copies of Jupiter (every branch), BIPS and SystemsWeb
  (with its uncommitted documents), the dispatcher from before stage 1 (`09b33c2`) against
  today's. Read-only commands -- `status`, `check`, each build's `status`, `check`, `format
  --dry-run`, `abandon --dry-run`, `candidates`, `suggest`, `project`, the gate hook -- identical;
  `id` and `id --parse` differ as D8 intends, and `index` no longer writes `VERSIONS.md` (D7).
  Writing commands on five old builds (`next`, `evidence`, `signoff`, `phase`, `--reopen`)
  identical apart from the publish gate line losing "with its version recorded" (D7) and stage
  1's clearer "several builds in progress" message. Trial adoption on the real teacher-dashboard
  branch found seven builds already live, so adoption now refuses a build whose own publish is
  signed off (one test). Adopting the two open builds ran to publish sign-off: 7 owed live checks
  restated, both closed and tagged; the only changes to their files were the state files and the
  generated navigation fence. 245 tests.
