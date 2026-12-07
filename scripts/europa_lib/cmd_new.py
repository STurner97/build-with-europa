"""new <slug> [--lite] [--title ...] -- scaffold a build, before anything else happens.

A new build is made of iterations (see layout), or with --lite a lite build: one piece of work,
every phase in one folder. The developer chooses. Old flat builds are no longer created; the
tests make them with tests/flat_builds.py.
"""

import os

from . import argv, build_id, cmd_index, docs, layout, model, state



def run(args, out):
    if not args or args[0].startswith("-"):
        out.usage("new <slug> [--lite] [--title \"Human title\"]")
        return 2
    if "--small" in args:
        out.fail("small builds are retired. For one piece of work, make a lite build: "
                 "europa new <slug> --lite")
        return 1
    lite = "--lite" in args

    slug = args[0]
    title = argv.value(args[1:], "--title") or slug.replace("-", " ").capitalize()
    if not build_id.SLUG_RE.match(slug):
        out.fail("slug must be lowercase words joined by hyphens: %r" % slug)
        return 1

    root = layout.repo_root()
    try:
        build = build_id.nested_name(root, slug)
    except build_id.IdError as exc:
        out.fail(str(exc))
        return 1
    path = layout.state_path(root, build)
    if os.path.exists(layout.build_dir(root, build)):
        # the name is the id, so a second build with it would share every link and tag
        out.fail("%s already exists; give this build another slug, or carry on with that one"
                 % _rel(root, layout.build_dir(root, build)))
        return 1
    os.makedirs(layout.build_dir(root, build))

    gate = model.LITE_GATES["1-scope"] if lite else model.BUILD_GATES["1-scope"]
    text = docs.template("lite/0-build.md" if lite else "build/0-build.md", {
        "BUILD": build,
        "ID": build,
        "TITLE": title,
        "FORMAT": str(model.FORMAT_LITE if lite else model.FORMAT_ITERATIONS),
        "GATE": gate,
        "NEXT": "scope the build with the developer: %s" % (
            "the problem and its requirements" if lite else "problems, outcomes, requirements"),
        "DATE": state.today(),
    })
    _write_with_owner(root, path, text)

    out.say("created %s%s" % (_rel(root, path), " (a lite build)" if lite else ""))
    if _scaffold_brief(root):
        out.say("created %s -- the project's facts go here, and europa reads them from here"
                % _rel(root, layout.brief_path(root)))
    cmd_index.run([], _quiet(out))
    out.say("next: europa phase 1-scope%s" % layout.build_arg(root, build))
    out.say("gate: %s" % gate)
    return 0


def _write_with_owner(root, path, text):
    owner = layout.current_user(root)
    if owner:
        # the developer who drives the build and signs its gates; the hook and current_build use
        # it to leave teammates' builds to their owners
        fm, body = state.parse(text)
        fm["owner"] = owner
        text = state.render(fm, body)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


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


def _rel(root, path):
    return os.path.relpath(path, root)
