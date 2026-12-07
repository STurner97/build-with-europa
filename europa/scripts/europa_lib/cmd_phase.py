"""phase <name> -- advance to a phase. Refuses the shortcuts that normalise half-done work."""

import os

from . import build_id, cmd_index, cmd_new, docs, layout, model, state


def run(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    force = "--force" in args
    reopen = "--reopen" in args
    if not wanted:
        out.usage("phase <%s> [build] [--force | --reopen]" % "|".join(model.PHASES))
        return 2

    root = layout.repo_root()
    build = wanted[1] if len(wanted) > 1 else layout.current_build(root)
    layout.flat_only(root, build, "phase")

    target = model.canonical(wanted[0])
    if target in model.RETIRED:
        out.fail("%s is a retired phase name; its work now lives in %s. Phases are: %s"
                 % (target, model.RETIRED[target], ", ".join(model.PHASES)))
        return 1
    if model.is_reserved(target):
        out.fail("%s is out of scope: releasing a published version is the developer's act, "
                 "not a phase. Phases are: %s" % (target, ", ".join(model.PHASES)))
        return 1
    if target not in model.PHASES:
        out.fail("unknown phase %r. Phases are: %s" % (target, ", ".join(model.PHASES)))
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

    # Going back is a deliberate act: a defect found in review that is too big to fix there
    # returns to code. It unsigns that phase and every later one, so the next sign-off is
    # real, and drops the accepted commit, which the re-acceptance records afresh.
    current = model.phase_index(fm.get("phase"))
    if model.phase_index(target) < current:
        if not reopen:
            out.fail("%s is behind the current phase %s. Going back unsigns it and every later "
                     "phase; pass --reopen to do that deliberately" % (target, fm.get("phase")))
            return 1
        later = model.PHASES[model.phase_index(target):]
        unsigned = [p for p in fm.get("signed_off", []) if p in later]
        fm["signed_off"] = [p for p in fm.get("signed_off", []) if p not in later]
        if model.phase_index(target) <= model.phase_index(model.ACCEPT_PHASE) and "accepted" in fm:
            del fm["accepted"]
            out.say("cleared accepted: the re-acceptance records a new commit")
        fm["reopened"] = sorted(set(fm.get("reopened", []) + [target]), key=model.phase_index)
        out.say("reopened %s; unsigned %s (recorded in reopened:)"
                % (target, ", ".join(unsigned) or "nothing"))

    signed = fm.get("signed_off", [])
    missing = [p for p in model.phases_before(target) if p not in signed]
    if missing and not force:
        out.fail("cannot enter %s: %s not signed off. Sign off first, or pass --force"
                 % (target, ", ".join(missing)))
        out.say("gate for %s: %s" % (missing[0], model.GATES[missing[0]]))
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
    fm["gate"] = model.GATES[target]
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
