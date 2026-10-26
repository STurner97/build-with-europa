"""phase <name> [build] [--force | --reopen] | phase publish [version]

Advance a build to a phase, refusing the shortcuts that normalise half-done work; or take the
version to publish, once every build in it is reviewed.
"""

import os

from . import cmd_index, docs, layout, model, state, versions


def run(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    force = "--force" in args
    reopen = "--reopen" in args
    if not wanted:
        out.usage("phase <%s> [build] [--force | --reopen] | phase publish [version]"
                  % "|".join(model.PHASES))
        return 2

    target = wanted[0]
    root = layout.repo_root()
    if target == "publish":
        return _publish(root, wanted[1] if len(wanted) > 1 else layout.current_version(root),
                        force, out)
    if target in model.RETIRED:
        out.fail("%s is a retired phase name; its work now lives in %s. Phases are: %s"
                 % (target, model.RETIRED[target], ", ".join(model.PHASES)))
        return 1
    if model.is_reserved(target):
        out.fail("%s is out of scope: releasing a published version is the developer's act, "
                 "not a phase. Phases are: %s" % (target, ", ".join(model.PHASES)))
        return 1
    if target not in model.PHASES:
        out.fail("unknown phase %r. A build's phases are: %s; a version's is publish"
                 % (target, ", ".join(model.PHASES)))
        return 1

    build = wanted[1] if len(wanted) > 1 else _build(root, reopen)
    path = layout.state_path(root, build)
    fm, body = state.read(path)

    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned and its code rolled back; start a new build instead "
                 "(pipeline new <build-name>)" % build)
        return 1
    if fm.get("status") == "blocked" and not force:
        out.fail("build is blocked on %s. Resolve it, or pass --force"
                 % (", ".join(fm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    # Going back is a deliberate act: a defect found in review that is too big to fix there
    # returns to development. It unsigns that phase and every later one, so the next sign-off is
    # real, and drops the accepted commit, which the next review records afresh.
    current = model.phase_index(fm.get("phase"))
    if model.phase_index(target) < current:
        if not reopen:
            out.fail("%s is behind the current phase %s. Going back unsigns it and every later "
                     "phase; pass --reopen to do that deliberately" % (target, fm.get("phase")))
            return 1
        later = model.PHASES[model.phase_index(target):]
        unsigned = [p for p in fm.get("signed_off", []) if p in later]
        fm["signed_off"] = [p for p in fm.get("signed_off", []) if p not in later]
        if "accepted" in fm:
            del fm["accepted"]
            out.say("cleared accepted: the next review records a new commit")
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
    doc = layout.phase_path(root, build, target)
    if not os.path.exists(doc):
        text = docs.template("%s.md" % target, {"ID": build})
        nav = docs.nav(root, build, target, fm, body)
        text, _ = docs.replace_region(text, docs.NAV_OPEN, docs.NAV_CLOSE, nav)
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write(text)
        changed.append("created %s" % layout.rel(root, doc))

    if fm.get("phase") != target:
        changed.append("phase %s -> %s" % (fm.get("phase"), target))
        fm["phase"] = target
    if fm.get("status") != "in-progress":
        changed.append("status %s -> in-progress" % fm.get("status"))
        fm["status"] = "in-progress"
    fm["gate"] = model.GATES[target]
    fm["next"] = "write the %s document" % model.PHASE_TITLES[target].lower()
    state.touch(fm)
    state.write(path, fm, body)
    changed.append("updated %s" % layout.rel(root, path))
    changed += ["updated %s" % p for p in cmd_index.refresh(root, layout.split(build)[0])]

    for line in changed:
        out.say(line)
    _model_line(target, out)
    return 0


def _build(root, reopen):
    try:
        return layout.current_build(root)
    except layout.LayoutError:
        latest = layout.builds_in(root, layout.current_version(root))
        if not reopen or not latest:
            raise
        # every build is reviewed, so reopening means going back into the latest
        return latest[-1]


def _publish(root, version, force, out):
    """The version moves to publish: its go-live is prepared once, for every build in it."""
    path = layout.version_path(root, version)
    fm, body = state.read(path)
    if fm.get("type") == "small":
        out.fail("version %s is small: its single sign-off approves it; there is no publish step"
                 % version)
        return 1
    if not layout.in_progress(fm):
        out.fail("version %s is already %s" % (version, versions.state_word(fm)))
        return 1
    builds = layout.states(root)
    names = versions.members(builds, version)
    unready = [b for b in names if not versions.is_reviewed(builds[b])]
    if not names:
        out.fail("version %s has no builds yet; start one: pipeline new <build-name>" % version)
        return 1
    if unready and not force:
        out.fail("cannot publish %s yet: %s" % (version, "; ".join(
            "%s is %s" % (b, versions.readiness(builds[b])) for b in unready)))
        return 1
    if fm.get("step") != "publish":
        out.say("version %s: step %s -> publish" % (version, fm.get("step")))
    fm["step"] = "publish"
    fm["status"] = "in-progress"
    fm["gate"] = model.GATES["publish"]
    fm["next"] = "write the go-live checklist, release notes, live checks and rollback"
    state.touch(fm)
    state.write(path, fm, body)
    out.say("updated %s" % layout.rel(root, path))
    _model_line("publish", out)
    return 0


def _model_line(step, out):
    out.say("gate: %s" % model.GATES[step])
    out.say("model: %s -- switch the session with /model %s if it is not already"
            % (model.PHASE_MODELS[step], model.PHASE_MODELS[step]))
