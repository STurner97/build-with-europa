"""iteration new <slug> [build] [--title ...] -- start the next iteration of a build.
iteration adopt <old build>... [build] -- take old flat builds in as iterations (D13).

An iteration takes part of the build's signed-off scope through design, code and review. Only one
is in progress at a time in a build, so the next starts once the last one's review is signed off.

An adopted build is an old flat build whose review is signed off: it counts as an iteration that
passed review, its folder stays where it is, and it goes live with the build that adopted it.
"""

import os
import re

from . import cmd_check, cmd_index, cmd_new, layout, model, nested, state

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


USAGE = ('iteration new <slug> [build] [--title "Human title"] | '
         'iteration adopt <old build>... [build]')


def run(args, out):
    if args and args[0] == "adopt":
        return _adopt(args[1:], out)
    if not args or args[0] != "new":
        out.usage(USAGE)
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


def _adopt(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    if not wanted:
        out.usage(USAGE)
        return 2
    root = layout.repo_root()
    named = [w for w in wanted if w in layout.builds(root) and layout.is_nested(root, w)]
    if len(named) > 1:
        out.fail("name one build to adopt into, not %s" % ", ".join(named))
        return 1
    build = named[0] if named else layout.current_build(root)
    if not layout.is_nested(root, build):
        out.fail("%s is an old flat build: only a build made of iterations adopts" % build)
        return 1
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    if fm.get("status") == "abandoned" or model.finished(fm):
        out.fail("%s is %s; adopt into a build in progress" % (
            build, "abandoned" if fm.get("status") == "abandoned" else "complete"))
        return 1
    if "1-scope" not in fm.get("signed_off", []):
        out.fail("the scope is not signed off yet: sign off 1-scope first. Its requirements cite "
                 "what each adopted build met, as <id>/<requirement>")
        return 1
    if fm.get("phase") == "5-publish":
        out.fail("%s is in publish; adopt before publish starts" % build)
        return 1

    olds = []
    for given in [w for w in wanted if w not in named]:
        old = _find(root, given)
        if old is None:
            out.fail("no build named %s (give the folder name, or its id)" % given)
            return 1
        reason = cmd_check.adoption_problem(root, old)
        if reason:
            out.fail("cannot adopt: %s" % reason)
            return 1
        elsewhere = cmd_check.adopted_elsewhere(root, old, build)
        if elsewhere:
            out.fail("cannot adopt: %s is already adopted by %s; a build goes live once"
                     % (old, ", ".join(elsewhere)))
            return 1
        olds.append(old)

    adopted = list(fm.get("adopted", []))
    for old in olds:
        if old in adopted:
            out.say("%s is already adopted" % old)
        else:
            adopted.append(old)
            out.say("adopted %s" % old)
    fm["adopted"] = adopted
    if fm.get("phase") == "1-scope":
        fm["phase"] = "iterating"
        fm["status"] = "in-progress"
        fm["gate"] = model.BUILD_GATES["iterating"]
    fm["next"] = "start the next iteration (europa iteration new <slug>), or move to publish " \
                 "(europa phase 5-publish) once every requirement is met"
    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))
    out.say("each counts as an iteration whose review is signed off; its folder stays where it is")
    out.say("cite what each met in 1-scope.md as <id>/<requirement>, e.g. %s/M1, so coverage "
            "(C27) counts it" % cmd_check._short(olds[0] if olds else adopted[0]))
    arg = layout.build_arg(root, build)
    out.say("next: europa iteration new <slug>%s, or europa phase 5-publish%s" % (arg, arg))
    return 0


def _find(root, given):
    """A build by its folder name, or by its id when exactly one folder has it."""
    builds = layout.builds(root)
    if given in builds:
        return given
    from . import build_id
    matches = [b for b in builds if (build_id.parse(b) or (None,))[0] == given]
    return matches[0] if len(matches) == 1 else None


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
