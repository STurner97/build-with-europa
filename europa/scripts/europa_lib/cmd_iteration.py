"""iteration new <slug> [build] [--title ...] -- start the next iteration of a build.

An iteration takes part of the build's signed-off scope through design, code and review. Only one
is in progress at a time in a build, so the next starts once the last one's review is signed off.
"""

import os
import re

from . import cmd_index, cmd_new, layout, model, nested, state

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def run(args, out):
    if not args or args[0] != "new":
        out.usage('iteration new <slug> [build] [--title "Human title"]')
        return 2
    rest = _without_flag(args[1:], "--title")
    wanted = [a for a in rest if not a.startswith("-")]
    if not wanted:
        out.usage('iteration new <slug> [build] [--title "Human title"]')
        return 2
    slug = wanted[0]
    title = _flag(args, "--title") or slug.replace("-", " ").capitalize()
    if not SLUG_RE.match(slug):
        out.fail("slug must be lowercase words joined by hyphens: %r" % slug)
        return 1

    root = layout.repo_root()
    build = wanted[1] if len(wanted) > 1 else layout.current_build(root)
    if not layout.is_nested(root, build):
        out.fail("%s is an old flat build: it has no iterations" % build)
        return 1
    path = layout.state_path(root, build)
    fm, body = state.read(path)

    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned; start a new build instead (europa new <slug>)" % build)
        return 1
    if "1-scope" not in fm.get("signed_off", []):
        out.fail("the scope is not signed off yet: an iteration takes requirements from an agreed "
                 "scope. Sign off 1-scope first")
        return 1
    if fm.get("phase") == "5-publish":
        out.fail("%s is in publish. To add work, go back first: europa phase 2-design --reopen "
                 "--iteration <name> reopens an iteration" % build)
        return 1
    busy = nested.unfinished(root, build)
    if busy:
        out.fail("%s is still in progress: one iteration at a time. Sign off its review, or "
                 "abandon it, before starting the next" % ", ".join(busy))
        return 1

    name = "%s-%s" % (nested.next_number(root, build), slug)
    os.makedirs(layout.iteration_dir(root, build, name))
    from . import docs
    text = docs.template("iteration/0-iteration.md", {
        "ITERATION": name,
        "BUILD": build,
        "TITLE": title,
        "GATE": model.ITERATION_GATES["2-design"],
        "NEXT": "design the requirements this iteration takes, and list them in takes:",
        "DATE": state.today(),
    })
    with open(layout.iteration_state_path(root, build, name), "w", encoding="utf-8") as fh:
        fh.write(text)
    created = nested.create_doc(root, build, "2-design", name)

    fm["iteration"] = name
    fm["phase"] = "iterating"
    fm["status"] = "in-progress"
    fm["gate"] = model.BUILD_GATES["iterating"]
    fm["next"] = "iteration %s: design" % name
    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))

    out.say("created %s" % os.path.relpath(layout.iteration_state_path(root, build, name), root))
    out.say("created %s" % os.path.relpath(created, root))
    out.say("in progress: %s, phase 2-design" % name)
    out.say("gate: %s" % model.ITERATION_GATES["2-design"])
    out.say("model: %s -- switch the session with /model %s if it is not already"
            % (model.PHASE_MODELS["2-design"], model.PHASE_MODELS["2-design"]))
    return 0


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


def _without_flag(args, name):
    """args with a valued flag and its value taken out, so the value is not read as a name."""
    if name in args:
        i = args.index(name)
        return args[:i] + args[i + 2:]
    return args
