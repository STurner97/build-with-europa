"""index -- regenerate every navigation header, and each version's list of its builds.

Only fenced generated regions are rewritten, so nothing anyone wrote is touched. There is no
project-wide index file any more: one regenerated on every branch conflicts on every merge, and
`pipeline status` answers the same question live.
"""

import os

from . import docs, layout, model, state


def run(args, out):
    root = layout.repo_root()
    changed = refresh(root)
    for path in changed:
        out.say("updated %s" % path)
    if not changed:
        out.say("already current")
    return 0


def refresh(root, version=None):
    """Regenerate the fenced regions, of one version or of all. Returns the paths it changed."""
    changed = []
    for name in [version] if version else layout.versions(root):
        path = layout.version_path(root, name)
        if os.path.exists(path) and _swap(path, docs.BUILDS_OPEN, docs.BUILDS_CLOSE,
                                          docs.builds_region(root, name)):
            changed.append(layout.rel(root, path))
        for build in layout.builds_in(root, name):
            try:
                fm, body = state.read(layout.state_path(root, build))
            except (OSError, state.StateError):
                continue
            for phase in model.PHASES:
                doc = layout.phase_path(root, build, phase)
                if os.path.exists(doc) and _refresh_nav(root, build, phase, fm, body, doc):
                    changed.append(layout.rel(root, doc))
    return changed


def _swap(path, opening, closing, region):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    new, found = docs.replace_region(text, opening, closing, region)
    if not found or new == text:
        return False
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new)
    return True


def _refresh_nav(root, build, phase, fm, body, path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    nav = docs.nav(root, build, phase, fm, body)
    new, found = docs.replace_region(docs.upgrade_legacy(text), docs.NAV_OPEN, docs.NAV_CLOSE, nav)
    if not found:
        new = _insert_nav(text, nav)
    if new == text:
        return False
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new)
    return True


def _insert_nav(text, nav):
    """A document with no nav region gets one, just below its title."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("# "):
            return "\n".join(lines[:i + 1] + ["", nav] + lines[i + 1:])
    return nav + "\n\n" + text
