"""A version's rules: whether its builds are ready, its scope is closed, its live checks are
owed and paid, and whether the commit that would go live carries anything unannounced.

Plain data in, problems out. Nothing here reads git or a file, so the rules are tested without a
repository; `gitread.tree_at` and the commands supply the data.
"""

import re

from . import layout, model

AGREED_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")
ALSO_HEADING = re.compile(r"^#{2,4}\s+Also in this commit\b", re.I)
SCOPE_HEADING = re.compile(r"^#{2,4}\s+Scope\b", re.I)
LIVE_HEADING = re.compile(r"^#{2,4}\s+Live checks\b", re.I)
CHECKLIST_HEADING = re.compile(r"^#{2,4}\s+Go-live checklist\b", re.I)
NOTES_HEADING = re.compile(r"^#{2,4}\s+Release notes\b", re.I)
ROLLBACK_HEADING = re.compile(r"^#{2,4}\s+Rolling back\b", re.I)
DELIVERED_HEADING = re.compile(r"^#{2,4}\s+What went live\b", re.I)
EDIT_LOG_HEADING = re.compile(r"^#{2,4}\s+Edit log\b", re.I)
DATED = re.compile(r"^\s*[-*]\s+[*_]*\d{4}-\d{2}-\d{2}")
SCOPE_ID = re.compile(r"^V\d+$")
# A scope item no build has taken, or settled, yet.
OPEN_SCOPE = re.compile(r"^(|-|—|planned|proposed|\?)$", re.I)
NOT_A_RESULT = re.compile(r"^(|-|—|pending|not yet run|waits for go-live|todo|tbd|\?)$", re.I)
NOTHING_OWED = re.compile(r"^(|-|—|no|none|nothing)$", re.I)


def is_reviewed(fm):
    return "4-review" in fm.get("signed_off", [])


def is_unfinished(fm):
    return not is_reviewed(fm) and fm.get("status") != "abandoned"


def readiness(fm):
    """One line for how far a build is from going live."""
    if is_reviewed(fm):
        return "reviewed"
    if fm.get("status") == "abandoned":
        return "abandoned"
    return "in %s (%s)" % (fm.get("phase", "?"), fm.get("status", "?"))


def state_word(fm):
    """Where a version stands, in the developer's words."""
    signed = fm.get("signed_off", [])
    if fm.get("status") == "abandoned":
        return "abandoned"
    if "live" in signed:
        return "live"
    if "publish" in signed:
        return "approved, waiting to go live"
    if fm.get("step") == "publish":
        return "being approved"
    return "building" if fm.get("type") != "small" else "small, in progress"


def members(builds, version):
    """A version's builds, from {build: front matter}, abandoned ones left out."""
    return [b for b, fm in builds.items()
            if layout.split(b)[0] == version and fm.get("status") != "abandoned"]


# ---- publish: is the version ready to be approved?

def ready(version, builds, at_commit, commit):
    """C28: every build in the version is reviewed in the working tree, and in the commit that
    would go live. A standard version with no build has nothing to approve."""
    names = members(builds, version)
    if not names:
        return [("C28", "version %s has no builds to publish" % version)]
    problems = []
    for build in names:
        if not is_reviewed(builds[build]):
            problems.append(("C28", "%s is not ready: it is %s"
                             % (build, readiness(builds[build]))))
        elif build not in at_commit:
            problems.append(("C28", "%s is not in %s: commit it first" % (build, commit)))
        elif not is_reviewed(at_commit[build]):
            problems.append(("C28", "%s's state file in %s does not show 4-review signed off; "
                                    "commit the sign-off" % (build, commit)))
    return problems


def earlier_not_live(version, branch, versions_at, tagged):
    """C32: versions on one branch go live in order. An approved version still not live is in
    every later commit on the branch, so approving the next one would take it live unannounced."""
    problems = []
    for name, fm in versions_at.items():
        if name == version or fm.get("branch") != branch:
            continue
        if "publish" in fm.get("signed_off", []) and name not in tagged:
            problems.append(("C32", "version %s is approved but not live yet; take it live "
                                    "first (/pipeline-live), then approve %s" % (name, version)))
    return problems


def scope_open(document):
    """C30: every scope item is taken by a build and done, moved to a later version, or dropped."""
    problems = []
    for cells in _table(document, SCOPE_HEADING):
        if SCOPE_ID.match(cells[0]) and (len(cells) < 3 or OPEN_SCOPE.match(_plain(cells[-1]))):
            problems.append(("C30", "scope item %s is still open: a build takes it, or it moves "
                                    "to a later version, or it is dropped" % cells[0]))
    return problems


def written(document, small=False):
    """C30: the version document says how it goes live and how it comes back."""
    problems = []
    for heading, what in ((CHECKLIST_HEADING, "Go-live checklist"),
                          (NOTES_HEADING, "Release notes"), (ROLLBACK_HEADING, "Rolling back")):
        if not _section(document, heading):
            problems.append(("C30", "the version document's %s is empty" % what))
    if not any(DATED.match(l) for l in _section(document, EDIT_LOG_HEADING)):
        problems.append(("C30", "the version document's edit log has no dated entry"))
    return problems


# ---- live checks

def owed(build, review_text):
    """Requirement ids a reviewed build owes to go-live, from its Requirements met table's last
    column, as `<NN>/<id>` the version's Live checks table names them by."""
    number = layout.split(build)[1].split("-")[0]
    found = []
    for cells in _table(review_text, re.compile(r"^#{2,4}\s+Requirements met\b", re.I)):
        if len(cells) >= 5 and re.match(r"^[MSC]\d+$", cells[0]) \
                and not NOTHING_OWED.match(_plain(cells[4])):
            found.append("%s/%s" % (number, cells[0]))
    return found


def live_rows(document):
    """{row id: result} from the version's Live checks table."""
    return {cells[0]: cells[-1] for cells in _table(document, LIVE_HEADING) if len(cells) >= 2}


def live_checks(owed_ids, document, need_results):
    """C25: every owed check has a row in Live checks, and, once live, a real result."""
    rows = live_rows(document)
    problems = []
    for rid in owed_ids:
        if rid not in rows:
            problems.append(("C25", "%s is owed a live check, but Live checks has no row for it"
                                    % rid))
        elif need_results and NOT_A_RESULT.match(_plain(rows[rid])):
            problems.append(("C25", "%s's live check has no result yet" % rid))
    if need_results:
        for rid, result in rows.items():
            if rid not in owed_ids and NOT_A_RESULT.match(_plain(result)):
                problems.append(("C25", "live check %s has no result yet" % rid))
    return problems


def delivered(document):
    """C30: once live, the version document says what went live, where, when and by whom."""
    if not _section(document, DELIVERED_HEADING):
        return [("C30", "the version document's What went live is empty")]
    return []


# ---- strays

def acknowledged(text):
    """{build: (reason, agreed)} from an Also in this commit table."""
    rows = {}
    for cells in _table(text, ALSO_HEADING):
        if len(cells) >= 4:
            rows[cells[0]] = (cells[2], cells[3])
    return rows


def strays(version, at_commit, document, commit):
    """C29: an unfinished build of another version is in the commit going live, and the developer
    has not acknowledged it with a reason it can go live."""
    known = acknowledged(document)
    problems = []
    for build, fm in at_commit.items():
        if layout.split(build)[0] == version or not is_unfinished(fm):
            continue
        message = _stray(build, commit, version, known.get(build))
        if message:
            problems.append(("C29", message))
    return problems


def _stray(build, commit, version, row):
    lead = "%s is unfinished and in %s, which takes version %s live, and " % (
        build, commit, version)
    if row is None:
        return lead + "the Also in this commit table has no row for it"
    reason, agreed = row
    if not reason:
        return lead + "its row in Also in this commit gives no reason it can go live"
    if not AGREED_DATE.match(agreed):
        return lead + "its row in Also in this commit is still %r: the developer has not agreed" \
                      % agreed
    return ""


# ---- tables

def _plain(cell):
    return re.sub(r"[*_`]", "", cell).strip()


def _table(text, heading):
    """Data rows of the first table under a heading, as lists of stripped cells."""
    rows = []
    for line in _section(text, heading):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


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
