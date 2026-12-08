"""Workflow vocabulary. The one place any of it is spelled out."""

# The phases of an old flat build: every phase document in one folder. Still read, finished and
# checked exactly as before; new ones are not created.
PHASES = ["1-requirements", "2-design", "3-code", "4-review", "5-publish"]

# A build made of iterations owns the scope and the go-live; between them it is iterating, one
# iteration at a time running design, code and review.
BUILD_PHASES = ["1-scope", "iterating", "5-publish"]
BUILD_SIGNED_PHASES = ["1-scope", "5-publish"]  # iterating is signed off iteration by iteration
ITERATION_PHASES = ["2-design", "3-code", "4-review"]

BUILD_GATES = {
    "1-scope": "developer agrees the scope: problems, outcomes, MoSCoW and Won't-have",
    "iterating": "every iteration has passed review and every Must is met by one",
    "5-publish": "developer confirms the build is live and works",
}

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
#   4  a lite build: one piece of work, every phase in one folder, no iterations
# Each later change to how a build is laid out or checked takes the next number, so every build
# keeps being read by the rules it was made under.
FORMAT_ITERATIONS = 3
FORMAT_LITE = 4

# A lite build: every phase and gate in one folder, no iterations.
LITE_PHASES = ["1-scope", "2-design", "3-code", "4-review", "5-publish"]
LITE_GATES = {
    "1-scope": "developer agrees the scope as a whole: the problem, MoSCoW and Won't-have",
    "2-design": "developer approves the design, and the rating of every check",
    "3-code": "developer accepts the build: every requirement accepted, tests passing, clean tree",
    "4-review": "documents true, final acceptance of what review changed, next steps written",
    "5-publish": "developer confirms the build is live and works",
}

# Releasing to the public is the developer's act: a phase name ending in it is refused by name,
# so the refusal can say why.
RESERVED = ["release"]

# Judgement phases on Opus; building and packaging on Sonnet. Advisory: phase and signoff print it.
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

# Phase names from the first five-phase model, mapped to where their work now lives. Refused: a
# build using them is migrated by hand (reference/migration.md).
RETIRED = {
    "3-implementation": "3-code",
    "4-testing": "3-code",
    "5-review": "4-review",
}

# Phase names renamed since, still accepted. A build written under the old name keeps it: its
# state file is read with the new name and written back with the old, and its 3-development.md
# stays the phase document. Old builds are never changed to suit a new process.
RENAMED = {"3-development": "3-code"}

# What an old-named phase document is called in navigation, so it reads as it always did.
RENAMED_TITLES = {"3-development": "Development"}

# The steps inside 3-code, recorded in step: for a resumed session. A note: check never reads it.
STEPS = ["write", "verify", "accept"]
# The newest flat format, which `europa format --upgrade` moves an old flat build to.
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
                 "published_by", "standards"]
# Versions are gone. An old flat build's version: and stage: lines are read and ignored; a
# build made of iterations has none.
RETIRED_KEYS = ["version", "stage"]
LIST_KEYS = ["signed_off", "signed_off_by", "blocked_on", "forced", "reopened", "takes",
             "adopted"]
# Keys that name the file's own build or iteration, rendered first. A build's iteration: names
# the one in progress; an iteration's names itself.
IDENTITY_KEYS = ["build", "iteration"]

GATES = {
    "1-requirements": "developer agrees the MoSCoW list, Won't-have included",
    "2-design": "developer approves the design and feature plan, including any revised MoSCoW",
    "3-code": "developer accepts the build: every Must accepted, tests passing, "
                     "clean tree",
    "4-review": "documents match reality, final acceptance passed, next steps written",
    "5-publish": "developer confirms the build is delivered and works -- installed, or live -- "
                 "or that there is nothing to publish",
}

# The five phases of a build made of iterations, in the order the whole process runs.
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
