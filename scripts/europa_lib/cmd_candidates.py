"""candidates [build] [--all] -- what earlier builds left for the next one to consider.

The requirements conversation starts from these, not from memory: the Won't-have rows still
waiting for a build, the review issues sent to a new build, the code-standards groups a design
left as candidates, and the review's next steps. It quotes them and decides nothing. Every one still needs the developer's yes before it is a requirement.
"""

import os
import re

from . import build_id, cmd_check, layout, model, state

# A Won't-have whose destination says it is settled is not a candidate.
SETTLED = re.compile(r"^\W*(dropped|moved|outside this workflow|done)\b", re.I)
OUTSIDE = re.compile(r"outside", re.I)
STANDARDS_HEADING = re.compile(r"^#{2,4}\s+Code standards\s*$")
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
        parsed = build_id.parse(build)
        number = parsed[0] if parsed else build  # a build named <date>.<branch>.<slug> is its id
        out.say("from %s" % build)
        _wont_haves(root, build, number, out)
        _outside_issues(root, build, number, out)
        _standards_candidates(root, build, number, out)
        _next_steps(root, build, out)
    return 0


def _finished(root, build):
    try:
        fm, _ = state.read(layout.state_path(root, build))
    except (OSError, state.StateError):
        return False
    return model.finished(fm)


def _reviews(root, build):
    """A build's review documents: its own, or each iteration's."""
    paths = [layout.phase_path(root, build, "4-review")]
    paths += [os.path.join(layout.iteration_dir(root, build, name), "4-review.md")
              for name in layout.iterations(root, build)]
    return [p for p in paths if os.path.exists(p)]


def _wont_haves(root, build, number, out):
    path = layout.phase_path(root, build, "1-scope")
    if not os.path.exists(path):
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
    rows = []
    for path in _reviews(root, build):
        lines = cmd_check._section(cmd_check._read(path), cmd_check.ISSUES_HEADING)
        for row in cmd_check._rows(lines or []):
            cells = cmd_check._cells(row)
            if len(cells) > 2 and OUTSIDE.search(cells[2]):
                rows.append("    %s  %s" % (number, _short(cells[0])))
    if rows:
        out.say("  review issues sent to a new build")
        for row in rows:
            out.say(row)


def _standards_candidates(root, build, number, out):
    """Audit groups an iteration's design found in the code it changed, left for a later build."""
    rows = []
    for name in layout.iterations(root, build):
        path = os.path.join(layout.iteration_dir(root, build, name), "2-design.md")
        if not os.path.exists(path):
            continue
        lines = cmd_check._section(cmd_check._read(path), STANDARDS_HEADING) or []
        for row in cmd_check._rows(lines):
            cells = cmd_check._cells(row)
            if len(cells) > 3 and cells[3].strip("` ").lower() == "candidate":
                rows.append("    %s  %s (%s, %s places), in %s" % (
                    number, _short(cells[0]), cells[1], cells[2],
                    os.path.relpath(path, root).replace(os.sep, "/")))
    if rows:
        out.say("  code-standards groups left as candidates")
        for row in rows:
            out.say(row)


def _next_steps(root, build, out):
    steps = []
    for path in _reviews(root, build):
        lines = cmd_check._section(cmd_check._read(path), cmd_check.NEXT_STEPS_HEADING) or []
        steps += [l.rstrip() for l in lines if l.strip()]
    if steps:
        out.say("  next steps, as review wrote them")
        for line in steps:
            out.say("    %s" % line)


def _short(text):
    text = re.sub(r"\*\*", "", text).strip()
    return text if len(text) <= WIDTH else text[:WIDTH - 1].rstrip() + "…"
