"""phase <name> -- advance to a phase. Refuses the shortcuts that normalise half-done work."""

import os

from . import build_id, cmd_index, cmd_new, docs, layout, model, nested, state


def run(args, out):
    named_iteration = _flag(args, "--iteration")
    positional = _without_flag(args, "--iteration")
    wanted = [a for a in positional if not a.startswith("-")]
    force = "--force" in args
    reopen = "--reopen" in args
    if not wanted:
        out.usage("phase <%s> [build] [--force | --reopen] [--iteration <name>]"
                  % "|".join(model.PHASES))
        return 2

    root = layout.repo_root()
    build = wanted[1] if len(wanted) > 1 else layout.current_build(root)
    if layout.is_nested(root, build):
        return _run_nested(root, build, model.canonical(wanted[0]), force, reopen,
                           named_iteration, out)
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    # an old flat build, or a lite build: every phase in the build's own folder
    lite = model.is_lite(fm)
    order, gates = model.phases(fm), model.gates(fm)
    if named_iteration:
        out.fail("%s is %s: it has no iterations" % (build, "a lite build" if lite else
                                                     "an old flat build"))
        return 1

    target = model.canonical(wanted[0])
    if target in model.RETIRED:
        out.fail("%s is a retired phase name; its work now lives in %s. Phases are: %s"
                 % (target, model.RETIRED[target], ", ".join(order)))
        return 1
    if model.is_reserved(target):
        out.fail("%s is out of scope: a release is the developer's act, not a phase. Phases are: "
                 "%s" % (target, ", ".join(order)))
        return 1
    if target not in order:
        out.fail("unknown phase %r. Phases are: %s" % (target, ", ".join(order)))
        return 1

    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned and its code rolled back; start a new build instead "
                 "(europa new <slug>)" % build)
        return 1
    if fm.get("status") == "blocked" and not force:
        out.fail("build is blocked on %s. Resolve it, or pass --force"
                 % (", ".join(fm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    # Going back is a deliberate act: a defect found in review that is too big to fix there
    # returns to code. It unsigns that phase and every later one, so the next sign-off is
    # real, and drops the accepted commit, which the re-acceptance records afresh.
    def index(phase):
        return model.phase_index(phase, fm)

    current = index(fm.get("phase"))
    if index(target) < current:
        if not reopen:
            out.fail("%s is behind the current phase %s. Going back unsigns it and every later "
                     "phase; pass --reopen to do that deliberately" % (target, fm.get("phase")))
            return 1
        later = order[index(target):]
        unsigned = [p for p in fm.get("signed_off", []) if p in later]
        fm["signed_off"] = [p for p in fm.get("signed_off", []) if p not in later]
        if index(target) <= index(model.ACCEPT_PHASE) and "accepted" in fm:
            del fm["accepted"]
            out.say("cleared accepted: the re-acceptance records a new commit")
        fm["reopened"] = sorted(set(fm.get("reopened", []) + [target]), key=index)
        out.say("reopened %s; unsigned %s (recorded in reopened:)"
                % (target, ", ".join(unsigned) or "nothing"))

    signed = fm.get("signed_off", [])
    missing = [p for p in model.phases_before(target, fm) if p not in signed]
    if missing and not force:
        out.fail("cannot enter %s: %s not signed off. Sign off first, or pass --force"
                 % (target, ", ".join(missing)))
        out.say("gate for %s: %s" % (missing[0], gates[missing[0]]))
        return 1
    if missing and force:
        fm["forced"] = sorted(set(fm.get("forced", []) + [target]))
        out.say("forced past unsigned: %s (recorded in forced:)" % ", ".join(missing))

    changed = []
    small = fm.get("size") == "small"
    doc = layout.phase_path(root, build, target)
    if small:
        out.say("size is small: no phase document, everything stays in 0-build.md")
    elif not os.path.exists(doc):
        if lite:
            text = docs.template("lite/%s.md" % target, {"ID": build})
        else:
            text = docs.template("%s.md" % target, {"ID": build_id.parse(build)[0]})
        nav = docs.nav(root, build, target, fm, body)
        text, _ = docs.replace_region(text, docs.NAV_OPEN, docs.NAV_CLOSE, nav)
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write(text)
        changed.append("created %s" % os.path.relpath(doc, root))

    entering = fm.get("phase") != target
    if entering:
        changed.append("phase %s -> %s" % (fm.get("phase"), target))
        fm["phase"] = target
    if fm.get("status") != "in-progress":
        changed.append("status %s -> in-progress" % fm.get("status"))
        fm["status"] = "in-progress"
    # code's steps are a note for a resumed session: every way into the phase starts at write,
    # and leaving it drops the line. Staying put keeps whatever step the work had reached.
    if target == model.ACCEPT_PHASE:
        if entering or "step" not in fm:
            fm["step"] = model.STEPS[0]
    elif "step" in fm:
        del fm["step"]
    fm["gate"] = gates[target]
    if small:
        fm["next"] = "work %s inside 0-build.md" % target
    elif target == model.ACCEPT_PHASE:
        fm["next"] = "write: the tests for the first feature, then its code"
    else:
        fm["next"] = "write the %s document" % model.PHASE_TITLES[target].lower()
    state.touch(fm)
    state.write(path, fm, body)

    cmd_index.run([], cmd_new._quiet(out))

    for line in changed or ["already at %s" % target]:
        out.say(line)
    out.say("gate: %s" % fm["gate"])
    out.say("model: %s -- switch the session with /model %s if it is not already"
            % (model.PHASE_MODELS[target], model.PHASE_MODELS[target]))
    return 0


def _run_nested(root, build, target, force, reopen, named_iteration, out):
    """phase for a build made of iterations: 1-scope and 5-publish move the build, 2-design,
    3-code and 4-review move its iteration in progress."""
    phases = nested.phase_list()
    if target == "iterating":
        out.fail("iterating is not entered by phase: start an iteration with "
                 "europa iteration new <slug>")
        return 1
    if target not in phases:
        out.fail("unknown phase %r. Phases are: %s" % (target, ", ".join(phases)))
        return 1

    path = layout.state_path(root, build)
    fm, body = state.read(path)
    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned and its code rolled back; start a new build instead "
                 "(europa new <slug>)" % build)
        return 1
    if fm.get("status") == "blocked" and not force:
        out.fail("build is blocked on %s. Resolve it, or pass --force"
                 % (", ".join(fm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    if nested.level(target) == "build":
        if named_iteration:
            out.fail("%s is the build's own phase; --iteration does not apply" % target)
            return 1
        return _build_phase(root, build, path, fm, body, target, force, reopen, out)
    return _iteration_phase(root, build, path, fm, body, target, force, reopen,
                            named_iteration, out)


def _build_phase(root, build, path, fm, body, target, force, reopen, out):
    changed = []
    signed = fm.get("signed_off", [])
    order = model.BUILD_PHASES
    here = fm.get("phase")

    if here in order and order.index(target) < order.index(here):
        # back to the scope: the build's framing changed. Its iterations stay as they are.
        if not reopen:
            out.fail("%s is behind the current phase %s. Going back unsigns it and publish; "
                     "pass --reopen to do that deliberately" % (target, here))
            return 1
        unsigned = [p for p in signed if p in ("1-scope", "5-publish")]
        fm["signed_off"] = [p for p in signed if p not in unsigned]
        fm["reopened"] = _add(fm.get("reopened", []), target)
        out.say("reopened %s; unsigned %s (recorded in reopened:)"
                % (target, ", ".join(unsigned) or "nothing"))

    if target == "5-publish":
        missing = [] if "1-scope" in fm.get("signed_off", []) else ["1-scope"]
        names = layout.iterations(root, build)
        busy = nested.unfinished(root, build)
        if not names and not fm.get("adopted"):
            missing.append("an iteration")
        elif busy:
            missing.append("the review of %s" % ", ".join(busy))
        if missing and not force:
            out.fail("cannot enter 5-publish: %s not signed off. Every iteration passes review "
                     "before the build goes live; or pass --force" % ", ".join(missing))
            return 1
        if missing:
            fm["forced"] = _add(fm.get("forced", []), target)
            out.say("forced past unsigned: %s (recorded in forced:)" % ", ".join(missing))
        if not missing:
            from .cmd_check import coverage
            unmet = coverage(root, build)
            if unmet and not force:
                out.fail("cannot enter 5-publish: the scope is not all met yet --\n%s\nStart an "
                         "iteration that takes what is left, or amend the scope to move it to "
                         "Won't have; or pass --force" % "\n".join("  " + m for _, m in unmet))
                return 1
            if unmet:
                fm["forced"] = _add(fm.get("forced", []), target)
                out.say("forced past unmet requirements (recorded in forced:)")
        if not busy:
            fm["iteration"] = ""

    created = nested.create_doc(root, build, target)
    if created:
        changed.append("created %s" % os.path.relpath(created, root))
    if here != target:
        changed.append("phase %s -> %s" % (here, target))
        fm["phase"] = target
    if fm.get("status") != "in-progress":
        changed.append("status %s -> in-progress" % fm.get("status"))
        fm["status"] = "in-progress"
    fm["gate"] = model.BUILD_GATES[target]
    fm["next"] = "write the %s document" % ("scope" if target == "1-scope" else "publish")
    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))
    return _report(out, changed, target, fm["gate"])


def _iteration_phase(root, build, path, fm, body, target, force, reopen, named_iteration, out):
    if "1-scope" not in fm.get("signed_off", []) and not force:
        out.fail("cannot enter %s: the scope is not signed off. Sign off 1-scope first, or pass "
                 "--force" % target)
        return 1
    if fm.get("phase") == "1-scope":
        out.fail("the scope is being changed (phase 1-scope): sign it off again before an "
                 "iteration moves on")
        return 1

    current = nested.current(fm)
    name = named_iteration or current
    if not name:
        out.fail("no iteration in progress; start one with: europa iteration new <slug>")
        return 1
    if name not in layout.iterations(root, build):
        out.fail("%s has no iteration %s (has: %s)"
                 % (build, name, ", ".join(layout.iterations(root, build)) or "none"))
        return 1
    busy = [n for n in nested.unfinished(root, build) if n != name]
    if busy:
        out.fail("%s is in progress: one iteration at a time. Sign off its review, or abandon "
                 "it, first" % ", ".join(busy))
        return 1

    ipath = layout.iteration_state_path(root, build, name)
    ifm, ibody = state.read(ipath)
    if ifm.get("status") == "abandoned":
        out.fail("iteration %s is abandoned" % name)
        return 1
    if ifm.get("status") == "blocked" and not force:
        out.fail("iteration %s is blocked on %s. Resolve it, or pass --force"
                 % (name, ", ".join(ifm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    order = model.ITERATION_PHASES
    signed = ifm.get("signed_off", [])
    here = ifm.get("phase")
    behind = here in order and order.index(target) < order.index(here)
    again = target in signed  # a signed-off phase, done again: the iteration's review included
    if behind or again:
        # a defect found later goes back into the iteration that owns the work: that phase and
        # every later one are unsigned, so the next sign-off is real
        if not reopen:
            out.fail("%s is %s in iteration %s. Going back unsigns it and every later phase; "
                     "pass --reopen to do that deliberately"
                     % (target, "signed off" if again and not behind else
                        "behind the current phase %s" % here, name))
            return 1
        later = order[order.index(target):]
        unsigned = [p for p in signed if p in later]
        ifm["signed_off"] = [p for p in signed if p not in later]
        if order.index(target) <= order.index("3-code") and "accepted" in ifm:
            del ifm["accepted"]
            out.say("cleared accepted: the re-acceptance records a new commit")
        ifm["reopened"] = _add(ifm.get("reopened", []), target)
        out.say("reopened %s in %s; unsigned %s (recorded in reopened:)"
                % (target, name, ", ".join(unsigned) or "nothing"))
        if fm.get("phase") == "5-publish":
            # the build goes back to iterating: publish starts again once this review is signed
            fm["signed_off"] = [p for p in fm.get("signed_off", []) if p != "5-publish"]
            fm["reopened"] = _add(fm.get("reopened", []), "iterating")
            out.say("build back from 5-publish to iterating")

    signed = ifm.get("signed_off", [])
    missing = [p for p in order[:order.index(target)] if p not in signed]
    if missing and not force:
        out.fail("cannot enter %s: %s not signed off in %s. Sign off first, or pass --force"
                 % (target, ", ".join(missing), name))
        out.say("gate for %s: %s" % (missing[0], model.ITERATION_GATES[missing[0]]))
        return 1
    if missing:
        ifm["forced"] = _add(ifm.get("forced", []), target)
        out.say("forced past unsigned: %s (recorded in forced:)" % ", ".join(missing))

    changed = []
    created = nested.create_doc(root, build, target, name)
    if created:
        changed.append("created %s" % os.path.relpath(created, root))
    entering = here != target
    if entering:
        changed.append("%s: phase %s -> %s" % (name, here, target))
        ifm["phase"] = target
    if ifm.get("status") != "in-progress":
        changed.append("%s: status %s -> in-progress" % (name, ifm.get("status")))
        ifm["status"] = "in-progress"
    # code's steps are a note for a resumed session, exactly as in a flat build
    if target == model.ACCEPT_PHASE:
        if entering or again or "step" not in ifm:
            ifm["step"] = model.STEPS[0]
    elif "step" in ifm:
        del ifm["step"]
    ifm["gate"] = model.ITERATION_GATES[target]
    ifm["next"] = "write: the tests for the first feature, then its code" \
        if target == model.ACCEPT_PHASE else "write the %s document" % \
        model.PHASE_TITLES[target].lower()
    state.touch(ifm)
    state.write(ipath, ifm, ibody)

    if current != name:
        changed.append("in progress: %s" % name)
    fm["iteration"] = name
    fm["phase"] = "iterating"
    fm["status"] = "in-progress"
    fm["gate"] = model.BUILD_GATES["iterating"]
    fm["next"] = "iteration %s: %s" % (name, model.PHASE_TITLES[target].lower())
    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))
    return _report(out, changed, target, ifm["gate"])


def _report(out, changed, target, gate):
    for line in changed or ["already at %s" % target]:
        out.say(line)
    out.say("gate: %s" % gate)
    out.say("model: %s -- switch the session with /model %s if it is not already"
            % (model.PHASE_MODELS[target], model.PHASE_MODELS[target]))
    return 0


def _add(values, item):
    return values + [item] if item not in values else values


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
