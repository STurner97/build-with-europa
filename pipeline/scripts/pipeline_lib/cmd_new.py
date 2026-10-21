"""new <slug> [--small] [--title ...] -- scaffold a build, before anything else happens."""

import os
import re

from . import build_id, cmd_index, docs, layout, model, state

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def run(args, out):
    if not args or args[0].startswith("-"):
        out.usage("new <slug> [--small] [--title \"Human title\"]")
        return 2

    slug = args[0]
    rest = args[1:]
    small = "--small" in rest
    title = _flag(rest, "--title") or slug.replace("-", " ").capitalize()

    if not SLUG_RE.match(slug):
        out.fail("slug must be lowercase words joined by hyphens: %r" % slug)
        return 1

    root = layout.repo_root()
    # The id alone is unique, so two developers may both pick a slug like login-page.
    try:
        ident = build_id.next_id(root, layout.builds(root))
    except build_id.IdError as exc:
        out.fail(str(exc))
        return 1
    build = "%s.%s" % (ident, slug)
    folder = layout.build_dir(root, build)
    os.makedirs(folder, exist_ok=True)

    path = layout.state_path(root, build)
    if os.path.exists(path):
        out.say("already there: %s" % _rel(root, path))
        return 0

    text = docs.template("0-build.md", {
        "BUILD": build,
        "ID": ident,
        "TITLE": title,
        "SIZE": "small" if small else "standard",
        "FORMAT": str(model.FORMAT),
        "GATE": model.GATES["1-requirements"],
        "NEXT": "scope the build with the developer",
        "DATE": state.today(),
    })
    owner = layout.current_user(root)
    if owner:
        # the developer who drives the build and signs its gates; the hook and current_build use
        # it to leave teammates' builds to their owners
        fm, body = state.parse(text)
        fm["owner"] = owner
        text = state.render(fm, body)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)

    out.say("created %s (size: %s)" % (_rel(root, path), "small" if small else "standard"))
    if _scaffold_brief(root):
        out.say("created %s -- the project's facts go here, and pipeline reads them from here"
                % _rel(root, layout.brief_path(root)))
    cmd_index.run([], _quiet(out))
    if not small:
        out.say("next: pipeline phase 1-requirements")
    out.say("gate: %s" % model.GATES["1-requirements"])
    return 0


def _scaffold_brief(root):
    """A project with no brief gets an empty one now, so the conversation has somewhere to land."""
    path = layout.brief_path(root)
    if os.path.exists(path):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(docs.template("project.md", {"TITLE": os.path.basename(root)}))
    return True


class _quiet:
    """Index regeneration is housekeeping; only its failures are worth a line."""

    def __init__(self, out):
        self._out = out

    def say(self, message):
        pass

    def fail(self, message):
        self._out.fail(message)

    def usage(self, line):
        self._out.usage(line)


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


def _rel(root, path):
    return os.path.relpath(path, root)
