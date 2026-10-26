"""A version: the builds that go live together, and whether they are ready to.

Plain data in, problems out. Nothing here reads git or a file, so the rules are tested without a
repository; `gitread.builds_at` and the commands supply the data.
"""

import re

from . import model

AGREED_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
ALSO_HEADING = re.compile(r"^#{2,4}\s+Also in this commit\b", re.I)


def is_finished(fm):
    return all(p in fm.get("signed_off", []) for p in model.PHASES)


def is_live(fm):
    """Unfinished and not abandoned: a build that still has work or a go-live ahead of it."""
    return not is_finished(fm) and fm.get("status") != "abandoned"


def is_waiting(fm):
    return fm.get("phase") == "5-publish" and fm.get("status") == model.WAITING


def members(builds, version):
    """The unfinished builds that name `version`, oldest first (the dict's order)."""
    return [b for b, fm in builds.items()
            if (fm.get("version") or "").strip() == version and is_live(fm)]


def readiness(fm):
    """One line for how far a member is from going live."""
    if is_waiting(fm):
        return "waiting"
    return "in %s (%s)" % (fm.get("phase", "?"), fm.get("status", "?"))


def acknowledged(text):
    """{build: (reason, agreed)} from the version document's Also in this commit table."""
    rows, inside = {}, False
    for line in text.split("\n"):
        if ALSO_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):
            break
        if inside and line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and cells[0] not in ("Build",) and not set(cells[0]) <= set("-: "):
                rows[cells[0]] = (cells[2], cells[3])
    return rows


def precheck(version, builds, at_commit, document, commit):
    """The go-live precheck, as (code, message). `builds` is the working tree's state files,
    `at_commit` the state files in the commit that would go live, `document` the version
    document's text (empty if none yet)."""
    problems = []
    names = members(builds, version)
    for build in names:
        fm = builds[build]
        if not is_waiting(fm):
            problems.append(("C28", "%s is not ready: it is %s" % (build, readiness(fm))))
        elif build not in at_commit:
            problems.append(("C28", "%s is not in %s: its state file is not there, so it is not "
                                    "merged to the branch going live" % (build, commit)))
        elif "4-review" not in at_commit[build].get("signed_off", []):
            problems.append(("C28", "%s's state file in %s does not show 4-review signed off"
                             % (build, commit)))

    known = acknowledged(document)
    for build, fm in at_commit.items():
        here = builds.get(build)
        if build in names or not is_live(fm) or (here is not None and not is_live(here)):
            continue
        problems.append(("C29", _stray(build, version, commit, known.get(build))))
    return [p for p in problems if p[1]]


def _stray(build, version, commit, row):
    """The message for a build in the go-live commit that is not in the version, or empty when
    the developer has acknowledged it."""
    lead = "%s is in %s but not in version %s, and " % (build, commit, version)
    if row is None:
        return lead + "the version document's Also in this commit table has no row for it"
    reason, agreed = row
    if not reason:
        return lead + "its row in Also in this commit gives no reason it can go live"
    if not AGREED_DATE.match(agreed):
        return lead + "its row in Also in this commit is still %r: the developer has not agreed" \
                      % agreed
    return ""
