"""status [build] -- the resume question, answered in one call."""

import os

from . import layout, model, state, versions


def run(args, out):
    root = layout.repo_root()
    all_builds = layout.builds(root)
    if not all_builds:
        out.say("no builds yet. start one with: pipeline new <slug>")
        return 0

    wanted = [a for a in args if not a.startswith("-")]
    if wanted:
        return _detail(root, wanted[0], out)

    rows, behind = [], []
    for build in all_builds:
        fm, _ = _safe_read(root, build)
        finished = all(p in fm.get("signed_off", []) for p in model.PHASES)
        if not finished and fm.get("status") not in ("abandoned", "unreadable") \
                and str(fm.get("format", "1")) != str(model.FORMAT):
            behind.append(build)
        rows.append((
            build,
            fm.get("phase", "?"),
            fm.get("status", "?"),
            ", ".join(fm.get("blocked_on", [])) or "-",
            fm.get("next", ""),
        ))

    widths = [max(len(r[i]) for r in rows + [("BUILD", "PHASE", "STATUS", "BLOCKED", "NEXT")])
              for i in range(5)]
    header = ("BUILD", "PHASE", "STATUS", "BLOCKED", "NEXT")
    out.say("  ".join(h.ljust(widths[i]) for i, h in enumerate(header)).rstrip())
    for row in rows:
        out.say("  ".join(c.ljust(widths[i]) for i, c in enumerate(row)).rstrip())
    for line in _versions(root, all_builds):
        out.say(line)
    for build in behind:
        out.say("note: %s is written to an older format than %s; to take on the current rules: "
                "pipeline format %s --upgrade" % (build, model.FORMAT, build))
    return 0


def _versions(root, all_builds):
    """One line per version with a member waiting: how many are, and what holds the rest."""
    builds = {b: _safe_read(root, b)[0] for b in all_builds}
    named = []
    for fm in builds.values():
        version = (fm.get("version") or "").strip()
        if versions.is_waiting(fm) and version not in named:
            named.append(version)
    lines = []
    for version in named:
        names = versions.members(builds, version)
        held = [b for b in names if not versions.is_waiting(builds[b])]
        line = "version %s: %d of %d waiting" % (version, len(names) - len(held), len(names))
        if held:
            line += "; held by %s" % ", ".join("%s %s" % (b, versions.readiness(builds[b]))
                                               for b in held)
        lines.append(line)
    return lines


def _detail(root, build, out):
    if build not in layout.builds(root):
        out.fail("no such build: %s (have: %s)" % (build, ", ".join(layout.builds(root)) or "none"))
        return 1
    fm, body = _safe_read(root, build)

    for key in model.REQUIRED_KEYS + model.OPTIONAL_KEYS:
        if key in fm and fm[key]:
            value = fm[key]
            out.say("%-11s %s" % (key + ":", ", ".join(value) if isinstance(value, list) else value))

    out.say("")
    out.say("documents:")
    for phase in model.PHASES:
        path = layout.phase_path(root, build, phase)
        mark = "x" if os.path.exists(path) else " "
        signed = " (signed off)" if phase in fm.get("signed_off", []) else ""
        out.say("  [%s] %s.md%s" % (mark, phase, signed))

    questions = state.open_questions(body)
    if questions:
        out.say("")
        out.say("open questions: %s" % ", ".join(sorted(questions)))
    return 0


def _safe_read(root, build):
    try:
        return state.read(layout.state_path(root, build))
    except (OSError, state.StateError) as exc:
        return {"build": build, "status": "unreadable", "next": str(exc)}, ""
