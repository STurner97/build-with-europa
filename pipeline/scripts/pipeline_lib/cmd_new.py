"""new <build-name> [--title ...] -- start a build in the current version.

A build is one scoped cycle -- requirements, design, development, review -- inside the version
on this branch. Its folder is numbered in order within the version, so the name the developer
chose only has to be unique there.
"""

import os

from . import cmd_index, docs, layout, model, state


def run(args, out):
    if not args or args[0].startswith("-"):
        out.usage("new <build-name> [--title \"Human title\"]")
        return 2

    name = args[0]
    title = _flag(args[1:], "--title") or name.replace("-", " ").capitalize()
    if not layout.NAME_RE.match(name):
        out.fail("a build name is lowercase words joined by hyphens: %r" % name)
        return 1

    root = layout.repo_root()
    version = layout.current_version(root)
    vfm, _ = state.read(layout.version_path(root, version))
    if vfm.get("type") == "small":
        out.fail("version %s is small: it has no builds; its work stays in its version.md"
                 % version)
        return 1
    if not layout.in_progress(vfm):
        out.fail("version %s is %s, so it takes no new builds; start the next version: "
                 "pipeline version new <name>" % (version, "approved" if vfm.get("status")
                                                    != "abandoned" else "abandoned"))
        return 1
    for existing in layout.builds_in(root, version):
        if layout.split(existing)[1].split("-", 1)[1] == name:
            out.say("already there: %s" % layout.rel(root, layout.state_path(root, existing)))
            return 0

    build = layout.next_build(root, version, name)
    path = layout.state_path(root, build)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = docs.template("0-build.md", {
        "BUILD": layout.split(build)[1],
        "ID": build,
        "TITLE": title,
        "VERSION": version,
        "FORMAT": str(model.FORMAT),
        "GATE": model.GATES["1-requirements"],
        "NEXT": "scope the build with the developer, from the version's scope",
        "DATE": state.today(),
    })
    fm, body = state.parse(text)
    owner = layout.current_user(root)
    if owner:
        # the developer who drives the build and signs its gates; the hook leaves teammates'
        # builds to their owners
        fm["owner"] = owner
    state.write(path, fm, body)
    out.say("created %s (build %s in version %s)" % (layout.rel(root, path), build, version))

    # A build starts in requirements, so its document exists from the start: a state file
    # naming a phase with no document is drift the hook would block on.
    doc = layout.phase_path(root, build, "1-requirements")
    text = docs.template("1-requirements.md", {"ID": build})
    text, _ = docs.replace_region(text, docs.NAV_OPEN, docs.NAV_CLOSE,
                                  docs.nav(root, build, "1-requirements", fm, body))
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write(text)
    out.say("created %s" % layout.rel(root, doc))
    for changed in cmd_index.refresh(root, version):
        out.say("updated %s" % changed)
    out.say("model: %s for requirements" % model.PHASE_MODELS["1-requirements"])
    return 0


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None
