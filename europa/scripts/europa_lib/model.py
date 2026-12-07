"""Workflow vocabulary. The one place any of it is spelled out."""

# The phases of an old flat build: every phase document in one folder. Builds made since 7 December
# 2026 are made of iterations instead (BUILD_PHASES, ITERATION_PHASES below); flat builds are still
# read, finished and checked exactly as before, but new ones are not created.
PHASES = ["1-requirements", "2-design", "3-code", "4-review", "5-publish"]

# A build made of iterations. The build owns the scope and the go-live: 1-scope is signed off, then
# the build is iterating -- one iteration at a time runs design, code and review -- then 5-publish
# takes every iteration live at once. Numbers follow the order the whole process runs in.
BUILD_PHASES = ["1-scope", "iterating", "5-publish"]
BUILD_SIGNED_PHASES = ["1-scope", "5-publish"]  # iterating is signed off iteration by iteration
ITERATION_PHASES = ["2-design", "3-code", "4-review"]

BUILD_GATES = {
    "1-scope": "developer agrees the scope: problems, outcomes, MoSCoW and Won't-have",
    "iterating": "every iteration has passed review and every Must is met by one",
    "5-publish": "developer confirms the build is live and works",
}

# An iteration's gates: the same phases as a flat build's 2 to 4, judged for one iteration.
ITERATION_GATES = {
    "2-design": "developer approves the design for the requirements this iteration takes",
    "3-code": "developer accepts the iteration: every requirement it takes accepted, tests "
              "passing, clean tree",
    "4-review": "documents true to the iteration, final acceptance passed, next steps written",
}

# A build's format: is the version of Europa's rules it was made under, and decides how it is read.
#   1  an old flat build from before the key existed (absent means 1)
#   2  an old flat build with agreed requirements, planned versions and the later checks; FORMAT,
#      the newest flat format, which `europa format --upgrade` moves a flat build to
#   3  a build made of iterations (7 December 2026)
#   4  a lite build: one piece of work, every phase in one folder, no iterations (plan L2, L8)
# Each later change to how a build is laid out or checked takes the next number, so every build
# keeps being read by the rules it was made under.
FORMAT_ITERATIONS = 3
FORMAT_LITE = 4

# A lite build (plans/lite-builds.md): every phase and gate of a build made of iterations (L1),
# in one folder, with no iteration layer (L2). Its phases run in the order a build made of
# iterations runs them, so its documents have the same names.
LITE_PHASES = ["1-scope", "2-design", "3-code", "4-review", "5-publish"]
LITE_GATES = {
    "1-scope": "developer agrees the scope as a whole: the problem, MoSCoW and Won't-have",
    "2-design": "developer approves the design, and the rating of every check",
    "3-code": "developer accepts the build: every requirement accepted, tests passing, clean tree",
    "4-review": "documents true, final acceptance of what review changed, next steps written",
    "5-publish": "developer confirms the build is live and works",
}

# Releasing -- putting a published version in front of the public -- is the developer's act and
# out of scope. Any phase name ending in it is refused by name, so the refusal can say why. (A
# deployed service's go-live is publish's, done by whoever the brief says, often by hand.)
RESERVED = ["release"]

# The model each phase is best done with. Judgement phases on Opus; building and packaging on
# Sonnet. Advisory: the dispatcher prints it, the europa skill pins it for the turn it loads in, and the
# developer switches the session with /model.
PHASE_MODELS = {
    "1-requirements": "opus",
    "1-scope": "opus",
    "2-design": "opus",
    "3-code": "sonnet",
    "4-review": "opus",
    "5-publish": "sonnet",
}

# Phases signed off against a commit, so their sign-off refuses a dirty tree.
CLEAN_TREE_PHASES = ["3-code", "4-review", "5-publish"]

# Phase names from the five-phase model, mapped to where their work now lives. Implementation and
# testing became one cycled phase, because acceptance testing found what unit tests could not and
# kept feeding back into the code. Refused: a build using them is migrated by hand.
RETIRED = {
    "3-implementation": "3-code",
    "4-testing": "3-code",
    "5-review": "4-review",
}

# Phase names renamed since, still accepted. 3-development became 3-code (2026-12-07), when the
# phase gained its write/verify/accept steps. A build written under the old name keeps it: its
# state file is read with the new name and written back with the old one, and its
# 3-development.md stays the phase document. Old builds are never changed to suit a new process.
RENAMED = {"3-development": "3-code"}

# What an old-named phase document is called in navigation, so it reads as it always did.
RENAMED_TITLES = {"3-development": "Development"}

# The steps inside 3-code. The developer moves between them at will; no sign-off between them.
# Recorded in the state file's step: line so a resumed session knows where the work was. A note,
# never enforced: check does not read it.
STEPS = ["write", "verify", "accept"]
# The template format a build was written to. A state file without the key is format 1. Checks
# added in a later format apply only to builds of that format or newer, so finished builds are
# judged by the rules they were written under; `europa format --upgrade` moves a build on.
FORMAT = 2

# Template sections a build may leave out, so `europa format` never adds them.
OPTIONAL_SECTIONS = {"User interface / front end", "Push-back on the requirements"}

# Headings the templates have renamed, old to new. `europa format` renames them in place.
HEADING_ALIASES = {"Slice plan": "Feature plan", "Slices": "Features",
                   "Distributable": "What was delivered", "Install test": "Delivery test",
                   "Withdrawing it": "Rolling back"}

STATUSES = ["in-progress", "awaiting-signoff", "blocked", "signed-off", "abandoned"]
SIZES = ["small", "standard"]

REQUIRED_KEYS = ["build", "phase", "status", "size", "gate", "next", "updated"]
BUILD_REQUIRED_KEYS = ["build", "phase", "status", "gate", "next", "updated"]
ITERATION_REQUIRED_KEYS = ["iteration", "phase", "status", "gate", "next", "updated"]
OPTIONAL_KEYS = ["owner", "format", "signed_off", "signed_off_by", "blocked_on", "forced", "accepted",
                 "reopened", "version", "stage", "rolled_back", "step", "takes", "adopted",
                 "published_by"]
# Versions are gone (D7). An old flat build's version: and stage: lines are read and ignored; a
# build made of iterations has none.
RETIRED_KEYS = ["version", "stage"]
LIST_KEYS = ["signed_off", "signed_off_by", "blocked_on", "forced", "reopened", "takes",
             "adopted"]
# Keys that name the file's own build or iteration, rendered first. A build's iteration: names
# the one in progress; an iteration's names itself.
IDENTITY_KEYS = ["build", "iteration"]

# MoSCoW section letter -> requirement id prefix. Drives the id/section match check.
MOSCOW = {"must": "M", "should": "S", "could": "C", "wont": "W"}

GATES = {
    "1-requirements": "developer agrees the MoSCoW list, Won't-have included",
    "2-design": "developer approves the design and feature plan, including any revised MoSCoW",
    "3-code": "developer accepts the build: every Must accepted, tests passing, "
                     "clean tree",
    "4-review": "documents match reality, final acceptance passed, next steps written",
    "5-publish": "developer confirms the build is delivered and works -- installed, or live -- "
                 "or that there is nothing to publish",
}

# The five phases of a build made of iterations, in the order the whole process runs (D10).
NESTED_ORDER = ["1-scope", "2-design", "3-code", "4-review", "5-publish"]

PHASE_TITLES = {
    "1-scope": "Scope",
    "1-requirements": "Requirements",
    "2-design": "Design",
    "3-code": "Code",
    "4-review": "Review",
    "5-publish": "Publish",
}

# The phase whose sign-off records the accepted commit.
ACCEPT_PHASE = "3-code"


def build_format(fm):
    """The format a build was made under; absent or unreadable means 1."""
    try:
        return int(str(fm.get("format") or "1").strip())
    except ValueError:
        return 1


def is_lite(fm):
    """A lite build, by the format it was made under."""
    return build_format(fm) == FORMAT_LITE


def has_iterations(fm):
    """A build made of iterations, by the format it was made under."""
    return build_format(fm) >= FORMAT_ITERATIONS and not is_lite(fm)


def phases(fm=None):
    """The phases of a build that keeps every phase in one folder: a lite build's, or an old flat
    build's. With no build, an old flat build's."""
    return LITE_PHASES if fm is not None and is_lite(fm) else PHASES


def gates(fm=None):
    """The gate of each phase of a build that keeps every phase in one folder."""
    return LITE_GATES if fm is not None and is_lite(fm) else GATES


def finished(fm):
    """A build is finished when its last phase is signed off: publish for a build made of
    iterations, every phase for a flat one. status: signed-off alone means only the current
    phase is."""
    signed = fm.get("signed_off", [])
    if has_iterations(fm):
        return "5-publish" in signed
    return all(p in signed for p in phases(fm))


def is_reserved(name):
    return name.split("-")[-1] in RESERVED


def canonical(phase):
    """The current name for a phase, given its current or renamed name."""
    return RENAMED.get(phase, phase)


def renamed_from(phase):
    """The old names that mean this phase."""
    return [old for old, new in RENAMED.items() if new == phase]


def phase_index(phase, fm=None):
    """Position in the build's phases (an old flat build's when no build is given), or -1."""
    order = phases(fm)
    return order.index(phase) if phase in order else -1


def phases_before(phase, fm=None):
    i = phase_index(phase, fm)
    return phases(fm)[:i] if i > 0 else []
