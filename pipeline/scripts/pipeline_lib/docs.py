"""Templates and the generated regions inside documents.

Generated regions are fenced with HTML comments, so index can refresh them without touching a
word anyone wrote.
"""

import os
import re

from . import layout, model, state, versions

NAV_OPEN = "<!-- pipeline:nav -->"
NAV_CLOSE = "<!-- /pipeline:nav -->"
BUILDS_OPEN = "<!-- pipeline:builds -->"
BUILDS_CLOSE = "<!-- /pipeline:builds -->"

# Fences written before the skill was renamed from gravity. Renamed in place on the next index,
# so an old document gains no second nav block.
LEGACY_PREFIX = "gravity:"

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "templates")

STATUS_WORDS = {
    "in-progress": "in progress",
    "awaiting-signoff": "awaiting sign-off",
    "blocked": "blocked",
    "signed-off": "signed off",
    "abandoned": "abandoned",
}


def template(name, tokens):
    """Load a template and substitute __TOKEN__ placeholders."""
    path = os.path.normpath(os.path.join(TEMPLATES, name))
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    for key, value in tokens.items():
        text = text.replace("__%s__" % key, value)
    return text


def phase_status(fm, phase):
    """How a given phase stands, from the state file alone."""
    if phase in fm.get("signed_off", []):
        return "signed off"
    if phase == fm.get("phase"):
        return STATUS_WORDS.get(fm.get("status"), fm.get("status", ""))
    if model.phase_index(phase) < model.phase_index(fm.get("phase", "")):
        return "unsigned"
    return "not started"


def nav(root, build, phase, fm, body):
    """The navigation header: where you are, and one hop to anywhere else in this build."""
    title = state.title_of(body) or "Build %s" % build
    index = model.phase_index(phase)
    line1 = "> **%s** · Phase %d of %d · %s" % (
        title, index + 1, len(model.PHASES), phase_status(fm, phase))

    parts = []
    if index > 0:
        prev = model.PHASES[index - 1]
        parts.append(_link("← %s" % model.PHASE_TITLES[prev], root, build, prev))
    parts.append("[State](0-build.md)")
    if index < len(model.PHASES) - 1:
        nxt = model.PHASES[index + 1]
        parts.append(_link("%s →" % model.PHASE_TITLES[nxt], root, build, nxt))
    parts.append("[Version %s](../version.md)" % layout.split(build)[0])

    return "%s\n%s\n%s\n%s" % (NAV_OPEN, line1, "> " + " · ".join(parts), NAV_CLOSE)


def builds_region(root, version):
    """The version's builds, generated: each linked, with where it stands."""
    lines = []
    for build in layout.builds_in(root, version):
        try:
            fm, body = state.read(layout.state_path(root, build))
        except (OSError, state.StateError):
            continue
        folder = layout.split(build)[1]
        # the state file's title is "Build <name> — <title>"; the list needs only the title
        title = (state.title_of(body) or folder).split(" — ")[-1]
        lines.append("- [%s](%s/0-build.md) — %s" % (title, folder, versions.readiness(fm)))
    return "%s\n%s\n%s" % (BUILDS_OPEN, "\n".join(lines) or "_No builds yet._", BUILDS_CLOSE)


def _link(label, root, build, phase):
    """Link a phase only if its document exists, so nav never points at nothing."""
    if os.path.exists(layout.phase_path(root, build, phase)):
        return "[%s](%s.md)" % (label, phase)
    return label


def upgrade_legacy(text):
    """Rename legacy fences to pipeline's. Only the markers change, never a word between them."""
    legacy = r"<!-- (/?)%s(\w+) -->" % re.escape(LEGACY_PREFIX)
    return re.sub(legacy, r"<!-- \1pipeline:\2 -->", text)


def replace_region(text, open_marker, close_marker, replacement):
    """Swap a fenced region. Returns (text, was_present).

    was_present is about the region, not about whether anything changed. Conflating the two is how
    an already-correct region gets a duplicate appended.
    """
    pattern = re.compile(
        "%s.*?%s" % (re.escape(open_marker), re.escape(close_marker)), re.S)
    if not pattern.search(text):
        return text, False
    return pattern.sub(lambda _: replacement, text, count=1), True
