"""candidates [build] [--all] -- what earlier builds left for the next one to consider.

The requirements conversation starts from these, not from memory: the Won't-have rows still
waiting for a build, the review issues sent to a new build, and the review's next steps. It quotes
them and decides nothing. Every one still needs the developer's yes before it is a requirement.
"""

import os
import re

from . import build_id, cmd_check, layout, model, state

# A Won't-have whose destination says it is settled is not a candidate.
SETTLED = re.compile(r"^\W*(dropped|moved|outside this workflow|done)\b", re.I)
OUTSIDE = re.compile(r"outside", re.I)
WIDTH = 160


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    if wanted:
        sources = wanted
    elif "--all" in args:
        sources = [b for b in layout.builds(root) if _finished(root, b)]
    else:
        finished = [b for b in layout.builds(root) if _finished(root, b)]
        sources = finished[-1:]
    if not sources:
        out.say("no finished build to draw candidates from")
        return 0

    for build in sources:
        number = build_id.parse(build)[0]
        out.say("from %s" % build)
        _wont_haves(root, build, number, out)
        _outside_issues(root, build, number, out)
        _next_steps(root, build, out)
    return 0


def _finished(root, build):
    try:
        fm, _ = state.read(layout.state_path(root, build))
    except (OSError, state.StateError):
        return False
    return all(p in fm.get("signed_off", []) for p in model.PHASES)


def _wont_haves(root, build, number, out):
    path = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(path):
        return
    text = cmd_check._read(path)
    rows = []
    for line in text.split("\n"):
        match = cmd_check.ROW_ID.match(line)
        if not match or not match.group(1).startswith("W"):
            continue
        cells = cmd_check._cells(line)
        where = cells[2] if len(cells) > 2 else ""
        if SETTLED.match(where):
            continue
        rows.append("    %s %s  %s -> %s" % (number, cells[0], _short(cells[1]), _short(where)))
    if rows:
        out.say("  won't-have, still waiting")
        for row in rows:
            out.say(row)


def _outside_issues(root, build, number, out):
    path = layout.phase_path(root, build, "4-review")
    if not os.path.exists(path):
        return
    lines = cmd_check._section(cmd_check._read(path), re.compile(r"^#{2,4}\s+Issues found", re.I))
    rows = []
    for row in cmd_check._rows(lines or []):
        cells = cmd_check._cells(row)
        if len(cells) > 2 and OUTSIDE.search(cells[2]):
            rows.append("    %s  %s" % (number, _short(cells[0])))
    if rows:
        out.say("  review issues sent to a new build")
        for row in rows:
            out.say(row)


def _next_steps(root, build, out):
    path = layout.phase_path(root, build, "4-review")
    if not os.path.exists(path):
        return
    lines = cmd_check._section(cmd_check._read(path), cmd_check.NEXT_STEPS_HEADING) or []
    steps = [l.rstrip() for l in lines if l.strip()]
    if steps:
        out.say("  next steps, as review wrote them")
        for line in steps:
            out.say("    %s" % line)


def _short(text):
    text = re.sub(r"\*\*", "", text).strip()
    return text if len(text) <= WIDTH else text[:WIDTH - 1].rstrip() + "…"
