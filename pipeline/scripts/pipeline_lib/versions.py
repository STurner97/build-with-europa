"""A version: the builds that go live together, and whether they are ready to.

Plain data in, problems out. Nothing here reads git or a file, so the rules are tested without a
repository; `gitread.builds_at` and the commands supply the data.
"""

import re

from . import model

AGREED_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
DATED_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}(\.\d+)?$")
ALSO_HEADING = re.compile(r"^#{2,4}\s+Also in this commit\b", re.I)
EDIT_LOG_HEADING = re.compile(r"^#{2,4}\s+Edit log\b", re.I)
DATED = re.compile(r"^\s*[-*]\s+[*_]*\d{4}-\d{2}-\d{2}")


def is_finished(fm):
    return all(p in fm.get("signed_off", []) for p in model.PHASES)


def is_live(fm):
    """Unfinished and not abandoned: a build that still has work or a go-live ahead of it."""
    return not is_finished(fm) and fm.get("status") != "abandoned"


def is_waiting(fm):
    return fm.get("phase") == "5-publish" and fm.get("status") == model.WAITING


def is_dated(version):
    """A version named by its go-live date: 2026-10-29, or 2026-10-29.2 for a second that day."""
    return bool(DATED_NAME.match(version))


def working_name(version):
    """C31, or nothing: a deployed version goes live under its date, so a version still carrying
    its working name has not been renamed. Refused, because the tag would use the name up."""
    if is_dated(version):
        return []
    return [("C31", "version %s is a working name, not a go-live date; rename it first: "
                    "pipeline version %s --rename <YYYY-MM-DD> (or pass --keep-name to tag it "
                    "as it is)" % (version, version))]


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
    """{build: (reason, agreed)} from an Also in this commit table."""
    rows = {}
    for line in _section(text, ALSO_HEADING):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[0] != "Build" and not set(cells[0]) <= set("-: "):
            rows[cells[0]] = (cells[2], cells[3])
    return rows


def precheck(version, builds, at_commit, document, commit):
    """The go-live precheck for a version, as (code, message). `builds` is the working tree's
    state files, `at_commit` the state files in the commit that would go live, `document` the
    version document's text (empty if none yet)."""
    names = members(builds, version)
    problems = []
    for build in names:
        if not is_waiting(builds[build]):
            problems.append(("C28", "%s is not ready: it is %s"
                             % (build, readiness(builds[build]))))
        else:
            problems += _merged(build, at_commit, commit)
    stages = sorted({builds[b].get("stage") for b in names if builds[b].get("stage")})
    if len(stages) > 1:
        # a distributable version is one package, so it is one stage
        problems.append(("C28", "version %s's members disagree on stage: %s"
                         % (version, ", ".join("%s %s" % (b, builds[b].get("stage") or "none")
                                               for b in names))))
    return problems + _strays(names, builds, at_commit, document, commit,
                              "not in version %s" % version)


def precheck_alone(build, builds, at_commit, document, commit):
    """The same precheck for a build going live on its own; `document` is its 5-publish.md."""
    return _merged(build, at_commit, commit) + _strays(
        [build], builds, at_commit, document, commit, "not going live with %s" % build)


def delivered(document):
    """C30: once a version has gone live its document says what went live, and when it changed."""
    problems = []
    if not _section(document, re.compile(r"^#{2,4}\s+What was delivered\b", re.I)):
        problems.append(("C30", "the version document's What was delivered is empty"))
    if not any(DATED.match(l) for l in _section(document, EDIT_LOG_HEADING)):
        problems.append(("C30", "the version document's edit log has no dated entry"))
    return problems


def _merged(build, at_commit, commit):
    if build not in at_commit:
        return [("C28", "%s is not in %s: its state file is not there, so it is not merged to "
                        "the branch going live" % (build, commit))]
    if "4-review" not in at_commit[build].get("signed_off", []):
        return [("C28", "%s's state file in %s does not show 4-review signed off"
                        % (build, commit))]
    return []


def _strays(going, builds, at_commit, document, commit, phrase):
    known = acknowledged(document)
    problems = []
    for build, fm in at_commit.items():
        here = builds.get(build)
        if build in going or not is_live(fm) or (here is not None and not is_live(here)):
            continue
        message = _stray(build, commit, phrase, known.get(build))
        if message:
            problems.append(("C29", message))
    return problems


def _stray(build, commit, phrase, row):
    """The message for a build in the go-live commit that is not going live with it, or empty
    when the developer has acknowledged it."""
    lead = "%s is in %s but %s, and " % (build, commit, phrase)
    if row is None:
        return lead + "the Also in this commit table has no row for it"
    reason, agreed = row
    if not reason:
        return lead + "its row in Also in this commit gives no reason it can go live"
    if not AGREED_DATE.match(agreed):
        return lead + "its row in Also in this commit is still %r: the developer has not agreed" \
                      % agreed
    return ""


def _section(text, heading):
    """The non-blank lines under a heading, up to the next heading."""
    lines, inside = [], False
    for line in text.split("\n"):
        if heading.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):
            break
        if inside and line.strip():
            lines.append(line)
    return lines
