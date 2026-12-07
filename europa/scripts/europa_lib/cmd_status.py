"""status [build] -- the resume question, answered in one call."""

import os

from . import layout, model, nested, state


def run(args, out):
    root = layout.repo_root()
    all_builds = layout.builds(root)
    if not all_builds:
        out.say("no builds yet. start one with: europa new <slug>")
        return 0

    wanted = [a for a in args if not a.startswith("-")]
    if wanted:
        return _detail(root, wanted[0], out)

    rows, behind = [], []
    adopters = nested.adopters(root)
    for build in all_builds:
        fm, _ = _safe_read(root, build)
        of_iterations = model.has_iterations(fm)
        finished = model.finished(fm)
        # format only tracks the flat templates; a build made of iterations, or a lite build, has
        # its own
        if not of_iterations and not model.is_lite(fm) and not finished \
                and fm.get("status") not in ("abandoned", "unreadable") \
                and model.build_format(fm) < model.FORMAT:
            behind.append(build)
        where, status, blocked, nxt = _phase(fm), fm.get("status", "?"), fm.get("blocked_on", []), \
            fm.get("next", "")
        if model.is_lite(fm):
            where += " (lite)"
        it = _iteration(root, build, fm) if of_iterations else None
        if it:
            # the iteration in progress is where the work is: its phase, status and next action
            name, ifm = it
            where = "%s %s" % (name, _phase(ifm))
            status, blocked, nxt = ifm.get("status", "?"), blocked + ifm.get("blocked_on", []), \
                ifm.get("next", "")
        if build in adopters:
            # waiting to go live with the build that adopted it (D13)
            status, nxt = "adopted", "goes live with %s" % adopters[build]
        rows.append((build, where, status, ", ".join(blocked) or "-", nxt))

    widths = [max(len(r[i]) for r in rows + [("BUILD", "PHASE", "STATUS", "BLOCKED", "NEXT")])
              for i in range(5)]
    header = ("BUILD", "PHASE", "STATUS", "BLOCKED", "NEXT")
    out.say("  ".join(h.ljust(widths[i]) for i, h in enumerate(header)).rstrip())
    for row in rows:
        out.say("  ".join(c.ljust(widths[i]) for i, c in enumerate(row)).rstrip())
    for build in behind:
        out.say("note: %s is written to an older format than %s; to take on the current rules: "
                "europa format %s --upgrade" % (build, model.FORMAT, build))
    return 0


def _phase(fm):
    """The phase, with the step inside it when code records one: 3-code/verify."""
    shown = state.phase_as_written(fm)
    step = fm.get("step")
    return "%s/%s" % (shown, step) if fm.get("phase") == model.ACCEPT_PHASE and step else shown


def _iteration(root, build, fm):
    """(name, front matter) of the iteration the build names as in progress, or None."""
    name = (fm.get("iteration") or "").strip()
    if not name:
        return None
    try:
        ifm, _ = state.read(layout.iteration_state_path(root, build, name))
    except (OSError, state.StateError) as exc:
        ifm = {"phase": "?", "status": "unreadable", "next": str(exc)}
    return name, ifm


def _detail(root, build, out):
    if build not in layout.builds(root):
        out.fail("no such build: %s (have: %s)" % (build, ", ".join(layout.builds(root)) or "none"))
        return 1
    fm, body = _safe_read(root, build)

    _keys(fm, out)

    out.say("")
    out.say("documents%s:" % (" (a lite build: every phase in one folder)"
                              if model.is_lite(fm) else ""))
    of_iterations = model.has_iterations(fm)
    if of_iterations:
        _nested_documents(root, build, fm, out)
    for phase in [] if of_iterations else model.phases(fm):
        path = layout.phase_path(root, build, phase)
        mark = "x" if os.path.exists(path) else " "
        signed = " (signed off)" if phase in fm.get("signed_off", []) else ""
        out.say("  [%s] %s%s" % (mark, os.path.basename(path), signed))

    questions = state.open_questions(body)
    if questions:
        out.say("")
        out.say("open questions: %s" % ", ".join(sorted(questions)))
    return 0


def _keys(fm, out, indent=""):
    order = model.IDENTITY_KEYS + model.REQUIRED_KEYS + model.OPTIONAL_KEYS
    for key in sorted(set(order), key=order.index):
        if key in fm and fm[key]:
            value = fm[key]
            out.say("%s%-11s %s" % (indent, key + ":",
                                    ", ".join(value) if isinstance(value, list) else value))


def _nested_documents(root, build, fm, out):
    """The build's own documents, then each iteration's, in the order the work runs."""
    def line(path, signed, indent="  "):
        mark = "x" if os.path.exists(path) else " "
        out.say("%s[%s] %s%s" % (indent, mark, os.path.basename(path),
                                 " (signed off)" if signed else ""))

    folder = layout.build_dir(root, build)
    line(os.path.join(folder, "1-scope.md"), "1-scope" in fm.get("signed_off", []))
    for name in layout.iterations(root, build):
        try:
            ifm, _ = state.read(layout.iteration_state_path(root, build, name))
        except (OSError, state.StateError):
            ifm = {}
        current = " (in progress)" if name == (fm.get("iteration") or "").strip() else ""
        out.say("  %s/%s" % (name, current))
        for phase in model.ITERATION_PHASES:
            line(os.path.join(folder, name, "%s.md" % phase), phase in ifm.get("signed_off", []),
                 "    ")
    for old in fm.get("adopted", []):
        try:
            ofm, _ = state.read(layout.state_path(root, old))
            how = "review signed off" if "4-review" in ofm.get("signed_off", []) else \
                "review NOT signed off"
            if ofm.get("published_by"):
                how = "went live with this build"
        except (OSError, state.StateError):
            how = "not found"
        out.say("  adopted %s (%s)" % (old, how))
    line(os.path.join(folder, "5-publish.md"), "5-publish" in fm.get("signed_off", []))


def _safe_read(root, build):
    try:
        return state.read(layout.state_path(root, build))
    except (OSError, state.StateError) as exc:
        return {"build": build, "status": "unreadable", "next": str(exc)}, ""
