"""Build and iteration names.

A build made since 7 December 2026 is named <YYYY-MM-DD>.<BRANCH>.<SLUG>, for example
2026-10-07.teacher-dashboard.deep-insights. The whole name is its id. It carries no counter: a
sequential number cannot be made safe under git, and the date, branch and slug together collide
only when the same work is started twice on one day, which `new` refuses. Who started it is
recorded in the state file's owner:, not in the name.

Its iterations are folders inside it named <NN>-<SLUG>, for example 01-slt-oversight.

A name says nothing about how a build is laid out: its state file's format: does (see model.py).
Older names are still read and never renamed, because their tags and links carry the name:
<INITIALS><YYMMDD>.<BRANCH>.<NN>.<SLUG> (21 October to 7 December 2026, the id being the first
four parts), <id>-<slug> (a hyphen before the slug, until 21 October 2026) and NN-slug.
"""

import datetime
import re
import subprocess
import unicodedata

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
COMPOSITE_RE = re.compile(r"^([A-Z]+)(\d{6})\.(%s)\.(\d{2,})\.(%s)$" % (SLUG, SLUG))
HYPHEN_RE = re.compile(r"^([A-Z]+)(\d{6})\.(%s)\.(\d{2,})-(%s)$" % (SLUG, SLUG))
LEGACY_RE = re.compile(r"^(\d{2})-(%s)$" % SLUG)
NESTED_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.(%s)\.(%s)$" % (SLUG, SLUG))
ITERATION_RE = re.compile(r"^(\d{2,})-(%s)$" % SLUG)


class IdError(Exception):
    pass


def _composite(name):
    """The match for either composite form: groups are initials, date, branch, number, slug."""
    return COMPOSITE_RE.match(name) or HYPHEN_RE.match(name)


def is_build(name):
    return bool(NESTED_RE.match(name) or COMPOSITE_RE.match(name) or HYPHEN_RE.match(name)
                or LEGACY_RE.match(name))


def is_iteration(name):
    return bool(ITERATION_RE.match(name))


def iteration_number(name):
    match = ITERATION_RE.match(name)
    return int(match.group(1)) if match else 0


def nested_name(root, slug, today=None):
    """The folder name a new build gets: today's date, this branch, and the slug."""
    where, _ = branch(root)
    return "%s.%s.%s" % ((today or datetime.date.today()).isoformat(), where, slug)


def parse(name):
    """(id, slug) for a build folder name, or None. The id is what documents and commits cite."""
    match = NESTED_RE.match(name)
    if match:
        return name, match.group(3)
    match = _composite(name)
    if match:
        return "%s%s.%s.%s" % match.group(1, 2, 3, 4), match.group(5)
    match = LEGACY_RE.match(name)
    if match:
        return match.group(1), match.group(2)
    return None


def parts(name):
    """Every part of a build name, for `europa id --parse`."""
    match = NESTED_RE.match(name)
    if match:
        return {"date": match.group(1), "branch": match.group(2), "slug": match.group(3)}
    match = _composite(name)
    if match:
        return {"initials": match.group(1), "date": match.group(2), "branch": match.group(3),
                "number": match.group(4), "slug": match.group(5)}
    match = LEGACY_RE.match(name)
    if match:
        return {"number": match.group(1), "slug": match.group(2)}
    return None


def sort_key(name):
    """Oldest first. Legacy numbers predate every dated name; dated names order by date, then
    who, then branch, then number or slug -- folder order is no longer chronological."""
    match = NESTED_RE.match(name)
    if match:
        day = match.group(1).replace("-", "")[2:]  # YYMMDD, to sort among the composite ids
        return (1, day, "", match.group(2), 0, match.group(3))
    match = _composite(name)
    if match:
        return (1, match.group(2), match.group(1), match.group(3), int(match.group(4)), "")
    match = LEGACY_RE.match(name)
    if match:
        return (0, "", "", "", int(match.group(1)), "")
    return (2, "", "", name, 0, "")


def initials(root):
    """(initials, where they came from). europa.initials wins, for two people who share them.

    pipeline.initials is the same setting from before the rename, still honoured.
    """
    for key in ("europa.initials", "pipeline.initials"):
        letters = _ascii_letters(_git_config(root, key) or "")
        if letters:
            return letters, "git config %s" % key
    name = _git_config(root, "user.name")
    letters = "".join(_ascii_letters(word)[:1] for word in name.split())
    if not letters:
        raise IdError("no initials to name the build by: set git config user.name, or "
                      "git config europa.initials")
    return letters, "user.name %r" % name


def branch(root):
    """(safe branch part, raw branch name). A detached HEAD names no branch, so it is refused."""
    found = subprocess.run(["git", "-C", root, "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True)
    raw = found.stdout.strip()
    if found.returncode != 0 or not raw:
        raise IdError("HEAD is detached: a build id names the branch it began on, so check out "
                      "a branch first")
    return safe_branch(raw), raw


def safe_branch(raw):
    """A branch name made safe for a folder and a tag: feature/X_y -> feature-x-y."""
    safe = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    return safe or "branch"


def date_part(today=None):
    return (today or datetime.date.today()).strftime("%y%m%d")


def next_id(root, existing, today=None):
    """The id the next build gets: the next number under this person's prefix for today."""
    who, _ = initials(root)
    where, _ = branch(root)
    prefix = "%s%s.%s." % (who, date_part(today), where)
    taken = []
    for name in existing:
        match = _composite(name)
        if match and name.startswith(prefix):
            taken.append(int(match.group(4)))
    return "%s%02d" % (prefix, max(taken) + 1 if taken else 1)


def _ascii_letters(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z]", "", plain).upper()


def _git_config(root, key):
    found = subprocess.run(["git", "-C", root, "config", key], capture_output=True, text=True)
    return found.stdout.strip()
