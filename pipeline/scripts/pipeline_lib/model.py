"""Workflow vocabulary. The one place any of it is spelled out.

Branch -> Version -> Builds. A branch holds versions over time, at most one of them in progress.
A version is the body of work that goes live together; a build is one scoped cycle inside it.
"""

# A build's phases. A build ends at review: going live is the version's, once, for every build.
PHASES = ["1-requirements", "2-design", "3-development", "4-review"]

# A version's steps. Standard: its builds, then publish (approved for go-live), then live (checked
# and tagged). Small: one file worked in one session; its single sign-off approves it for go-live.
VERSION_STEPS = ["build", "publish", "live"]
VERSION_TYPES = ["standard", "small"]

# Releasing -- putting a published version in front of the public -- is the developer's act and
# out of scope. Any phase name ending in it is refused by name, so the refusal can say why.
RESERVED = ["release"]

# The model each step is best done with. Judgement on Opus; building and the go-live checklist on
# Sonnet; walking live checks already written, and tagging, on Haiku. Advisory: the dispatcher
# prints it, the skills pin it for the turn they load in, the developer switches with /model.
PHASE_MODELS = {
    "1-requirements": "opus",
    "2-design": "opus",
    "3-development": "sonnet",
    "4-review": "opus",
    "publish": "sonnet",
    "live": "haiku",
    "small": "sonnet",
}

# The slash command that starts each step, so a sign-off can say exactly what to type next.
SKILLS = {
    "1-requirements": "/pipeline-requirements",
    "2-design": "/pipeline-design",
    "3-development": "/pipeline-develop",
    "4-review": "/pipeline-review",
    "publish": "/pipeline-publish",
    "live": "/pipeline-live",
    "small": "/pipeline-small",
}

# Review is where the build is committed and its commit pinned: development is accepted feature
# by feature through user acceptance testing, and only reviewed code is worth pinning.
ACCEPT_PHASE = "4-review"
CLEAN_TREE_PHASES = ["4-review"]
# The phase whose document carries the UAT verdicts, one per Must.
UAT_PHASE = "3-development"

# Phase names from older models, mapped to where their work now lives.
RETIRED = {
    "3-implementation": "3-development",
    "4-testing": "3-development",
    "5-review": "4-review",
    "5-publish": "publish (the version's, not a build's)",
}
# The template format a document was written to. Format 3 is version-first; older builds move
# across with `pipeline format --upgrade`. A newer format than this copy knows is left alone.
FORMAT = 3

# Template sections a document may leave out, so `pipeline format` never adds them.
OPTIONAL_SECTIONS = {"User interface / front end", "Push-back on the requirements",
                     "Also in this commit"}

# Headings the templates have renamed, old to new. `pipeline format` renames them in place.
HEADING_ALIASES = {"Slice plan": "Feature plan", "Slices": "Features",
                   "Acceptance": "User acceptance testing"}

STATUSES = ["in-progress", "awaiting-signoff", "blocked", "signed-off", "abandoned"]

REQUIRED_KEYS = ["build", "phase", "status", "gate", "next", "updated"]
OPTIONAL_KEYS = ["owner", "format", "signed_off", "signed_off_by", "blocked_on", "forced",
                 "accepted", "reopened", "rolled_back"]
VERSION_REQUIRED_KEYS = ["version", "type", "branch", "step", "status", "gate", "next",
                         "updated"]
VERSION_OPTIONAL_KEYS = ["owner", "format", "signed_off", "signed_off_by", "blocked_on",
                         "approved", "live", "accepted"]
LIST_KEYS = ["signed_off", "signed_off_by", "blocked_on", "forced", "reopened"]

# MoSCoW section letter -> requirement id prefix. Drives the id/section match check.
MOSCOW = {"must": "M", "should": "S", "could": "C", "wont": "W"}

GATES = {
    "1-requirements": "developer agrees the MoSCoW list, Won't-have included",
    "2-design": "developer approves the design and feature plan, including any revised MoSCoW",
    "3-development": "developer accepts every feature through user acceptance testing",
    "4-review": "documents match reality, final acceptance passed, next steps written, "
                "build committed",
    "publish": "developer approves the version for go-live: every build reviewed, scope "
               "closed, checklist and release notes written, precheck clean",
    "live": "developer confirms the version is live and every live check has a result",
    "small": "developer accepts the version through user acceptance testing and approves it "
             "for go-live",
}

# What the developer is approving at each gate, for the sign-off banner.
DELIVERABLES = {
    "1-requirements": "the build's MoSCoW list, Won't-haves included",
    "2-design": "the design, its feature plan and any push-back",
    "3-development": "every feature, accepted through user acceptance testing",
    "4-review": "the reviewed build at its commit, with the project's docs brought up to date",
    "publish": "the version going live: its go-live checklist, release notes and rollback",
    "live": "the version as live, with every live check's result",
    "small": "the small version: its requirements met and its go-live checklist",
}

PHASE_TITLES = {
    "1-requirements": "Requirements",
    "2-design": "Design",
    "3-development": "Development",
    "4-review": "Review",
    "publish": "Publish",
    "live": "Live",
    "small": "Small version",
}


def is_reserved(name):
    return name.split("-")[-1] in RESERVED


def phase_index(phase):
    """Position in PHASES, or -1."""
    return PHASES.index(phase) if phase in PHASES else -1


def phases_before(phase):
    i = phase_index(phase)
    return PHASES[:i] if i > 0 else []
