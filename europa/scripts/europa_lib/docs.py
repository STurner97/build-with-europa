"""Templates and the generated regions inside documents.

Generated regions are fenced with HTML comments, so index can refresh them without touching a
word anyone wrote.
"""

import os
import re

from . import layout, model, state

NAV_OPEN = "<!-- europa:nav -->"
NAV_CLOSE = "<!-- /europa:nav -->"
INDEX_OPEN = "<!-- europa:index -->"
INDEX_CLOSE = "<!-- /europa:index -->"

# Fences written before the skill was renamed from gravity. Renamed in place on the next index,
# so an old document gains no second nav block.
LEGACY_PREFIX = "gravity:"

# Fences written before the skill was renamed from pipeline to europa. Unlike gravity's, these are
# kept as written: the dispatcher reads them as europa's and writes them back unchanged, so a
# build's documents never change just because the skill was renamed.
KEPT_PREFIX = "pipeline:"
_KEPT_RE = re.compile(r"<!-- (/?)%s(\w+) -->" % re.escape(KEPT_PREFIX))
_OWN_RE = re.compile(r"<!-- (/?)europa:(\w+) -->")

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "templates")
REFERENCE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "reference")


def reference(name):
    """A reference document's text, as a starting point a project copies and then owns."""
    with open(os.path.normpath(os.path.join(REFERENCE, name)), encoding="utf-8") as fh:
        return fh.read()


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
    if model.phase_index(phase, fm) < model.phase_index(fm.get("phase", ""), fm):
        return "unsigned"
    return "not started"


def nav(root, build, phase, fm, body):
    """The navigation header: where you are, and one hop to anywhere else in this build."""
    title = state.title_of(body) or "Build %s" % build
    order = model.phases(fm)
    index = model.phase_index(phase, fm)
    if model.is_lite(fm):
        line1 = "> **%s** · Lite build · Phase %d of %d: %s · %s" % (
            title, index + 1, len(order), model.PHASE_TITLES[phase], phase_status(fm, phase))
    else:
        line1 = "> **%s** · Phase %d of %d · %s" % (
            title, index + 1, len(order), phase_status(fm, phase))

    parts = []
    if index > 0:
        prev = order[index - 1]
        parts.append(_link("← %s" % _title(root, build, prev), root, build, prev))
    parts.append("[State](0-build.md)")
    if index < len(order) - 1:
        nxt = order[index + 1]
        parts.append(_link("%s →" % _title(root, build, nxt), root, build, nxt))
    parts.append("[All builds](../README.md)")

    return "%s\n%s\n%s\n%s" % (NAV_OPEN, line1, "> " + " · ".join(parts), NAV_CLOSE)


def nested_nav(root, build, phase, fm, body, iteration=None, ifm=None, ibody=""):
    """The navigation header of a document in a build made of iterations: where you are -- the
    build, the iteration, the phase -- and one hop to the build's other documents."""
    title = state.title_of(body) or "Build %s" % build
    number = model.NESTED_ORDER.index(phase) + 1
    where = "Phase %d of %d: %s" % (number, len(model.NESTED_ORDER), model.PHASE_TITLES[phase])
    folder = layout.build_dir(root, build)

    def link(label, rel, base):
        return "[%s](%s)" % (label, rel) if os.path.exists(os.path.join(base, rel)) else label

    if iteration:
        here = os.path.join(folder, iteration)
        line1 = "> **%s** · %s · %s · %s" % (
            title, state.title_of(ibody) or "Iteration %s" % iteration, where,
            _nested_status(ifm or {}, phase, ["iterating"] + model.ITERATION_PHASES))
        order = model.ITERATION_PHASES
        i = order.index(phase)
        parts = [link("← Scope", "../1-scope.md", here) if i == 0 else
                 link("← %s" % model.PHASE_TITLES[order[i - 1]], "%s.md" % order[i - 1], here)]
        parts += ["[Iteration](0-iteration.md)", "[Build](../0-build.md)"]
        parts.append(link("Publish →", "../5-publish.md", here) if i == len(order) - 1 else
                     link("%s →" % model.PHASE_TITLES[order[i + 1]], "%s.md" % order[i + 1], here))
        parts.append("[All builds](../../README.md)")
    else:
        line1 = "> **%s** · %s · %s" % (title, where,
                                        _nested_status(fm, phase, model.BUILD_PHASES))
        parts = ["[State](0-build.md)"]
        if phase == "5-publish":
            parts.insert(0, link("← Scope", "1-scope.md", folder))
        names = layout.iterations(root, build)
        if names:
            parts.append("Iterations: " + ", ".join(
                "[%s](%s/0-iteration.md)" % (n, n) for n in names))
        adopted = fm.get("adopted", [])
        if adopted:
            from . import build_id
            parts.append("Adopted: " + ", ".join(
                "[%s](../%s/0-build.md)" % ((build_id.parse(a) or (a,))[0], a) for a in adopted))
        if phase == "1-scope":
            parts.append(link("Publish →", "5-publish.md", folder))
        parts.append("[All builds](../README.md)")
    return "%s\n%s\n%s\n%s" % (NAV_OPEN, line1, "> " + " · ".join(parts), NAV_CLOSE)


def _nested_status(fm, phase, order):
    """How a phase stands at one level of a build made of iterations."""
    if phase in fm.get("signed_off", []):
        return "signed off"
    if fm.get("status") == "abandoned":
        return "abandoned"
    if phase == fm.get("phase"):
        return STATUS_WORDS.get(fm.get("status"), fm.get("status", ""))
    if phase in order and fm.get("phase") in order and order.index(phase) < order.index(fm["phase"]):
        return "unsigned"
    return "not started"


def _link(label, root, build, phase):
    """Link a phase only if its document exists, so nav never points at nothing."""
    path = layout.phase_path(root, build, phase)
    if os.path.exists(path):
        return "[%s](%s)" % (label, os.path.basename(path))
    return label


def _title(root, build, phase):
    return layout.phase_title(layout.phase_path(root, build, phase))


def upgrade_legacy(text):
    """Rename legacy fences to europa's. Only the markers change, never a word between them."""
    legacy = r"<!-- (/?)%s(\w+) -->" % re.escape(LEGACY_PREFIX)
    return re.sub(legacy, r"<!-- \1europa:\2 -->", text)


def read_fences(text):
    """(text with europa's fences, whether it had pipeline's). Pair with write_fences."""
    if not _KEPT_RE.search(text):
        return text, False
    return _KEPT_RE.sub(r"<!-- \1europa:\2 -->", text), True


def write_fences(text, kept):
    """Put a document's pipeline: fences back, if read_fences found them."""
    return _OWN_RE.sub(r"<!-- \1%s\2 -->" % KEPT_PREFIX, text) if kept else text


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
