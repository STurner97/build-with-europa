"""Workflow vocabulary. The one place any of it is spelled out."""

PHASES = ["1-requirements", "2-design", "3-code", "4-review", "5-publish"]

# Releasing -- putting a published version in front of the public -- is the developer's act and
# out of scope. Any phase name ending in it is refused by name, so the refusal can say why. (A
# deployed service's go-live is publish's, done by whoever the brief says, often by hand.)
RESERVED = ["release"]

# A distributed version's stage. Alpha: developer testing, more builds needed, not public. Beta:
# public or third-party testing, mostly complete. Full: the public final release, a new major.
# A deployed service has no stage.
STAGES = ["alpha", "beta", "full"]

# The model each phase is best done with. Judgement phases on Opus; building and packaging on
# Sonnet. Advisory: the dispatcher prints it, the skills pin it for the turn they load in, and the
# developer switches the session with /model.
PHASE_MODELS = {
    "1-requirements": "opus",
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
OPTIONAL_KEYS = ["owner", "format", "signed_off", "signed_off_by", "blocked_on", "forced", "accepted",
                 "reopened", "version", "stage", "rolled_back", "step"]
LIST_KEYS = ["signed_off", "signed_off_by", "blocked_on", "forced", "reopened"]

# MoSCoW section letter -> requirement id prefix. Drives the id/section match check.
MOSCOW = {"must": "M", "should": "S", "could": "C", "wont": "W"}

GATES = {
    "1-requirements": "developer agrees the MoSCoW list, Won't-have included",
    "2-design": "developer approves the design and feature plan, including any revised MoSCoW",
    "3-code": "developer accepts the build: every Must accepted, tests passing, "
                     "clean tree",
    "4-review": "documents match reality, final acceptance passed, next steps written",
    "5-publish": "developer confirms the build is delivered and works -- installed, or live -- "
                 "with its version recorded, or that there is nothing to publish",
}

PHASE_TITLES = {
    "1-requirements": "Requirements",
    "2-design": "Design",
    "3-code": "Code",
    "4-review": "Review",
    "5-publish": "Publish",
}

# The phase whose sign-off records the accepted commit. Deliberately not called a beta: alpha,
# beta and full are stages of a released version, which can span several builds.
ACCEPT_PHASE = "3-code"

# A version of "none" records that a build publishes nothing of its own: its work goes out in the
# next build that has a version.
NO_VERSION = "none"


def is_reserved(name):
    return name.split("-")[-1] in RESERVED


def canonical(phase):
    """The current name for a phase, given its current or renamed name."""
    return RENAMED.get(phase, phase)


def renamed_from(phase):
    """The old names that mean this phase."""
    return [old for old, new in RENAMED.items() if new == phase]


def phase_index(phase):
    """Position in PHASES, or -1."""
    return PHASES.index(phase) if phase in PHASES else -1


def phases_before(phase):
    i = phase_index(phase)
    return PHASES[:i] if i > 0 else []
