"""Build names: <INITIALS><YYMMDD>.<BRANCH>.<NN>.<SLUG>. Unique without coordination.

The id is the first four parts, <INITIALS><YYMMDD>.<BRANCH>.<NN>; documents and commits cite it.

A sequential number cannot be made safe under git: two developers on two branches allocate the
same one, and no scan can see a push that has not happened yet. Who, when and on which branch
together can only collide with yourself, and a scan of your own folders rules that out.

Two older forms are still read and never renamed, because their tags and links already carry the
name: `<id>-<slug>` (a hyphen before the slug, used until 21 October 2026) and `NN-slug`.
"""

import datetime
import re
import subprocess
import unicodedata

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
COMPOSITE_RE = re.compile(r"^([A-Z]+)(\d{6})\.(%s)\.(\d{2,})\.(%s)$" % (SLUG, SLUG))
HYPHEN_RE = re.compile(r"^([A-Z]+)(\d{6})\.(%s)\.(\d{2,})-(%s)$" % (SLUG, SLUG))
LEGACY_RE = re.compile(r"^(\d{2})-(%s)$" % SLUG)


class IdError(Exception):
    pass


def _composite(name):
    """The match for either composite form: groups are initials, date, branch, number, slug."""
    return COMPOSITE_RE.match(name) or HYPHEN_RE.match(name)


def is_build(name):
    return bool(COMPOSITE_RE.match(name) or HYPHEN_RE.match(name) or LEGACY_RE.match(name))


def parse(name):
    """(id, slug) for a build folder name, or None. The id is what documents and commits cite."""
    match = _composite(name)
    if match:
        return "%s%s.%s.%s" % match.group(1, 2, 3, 4), match.group(5)
    match = LEGACY_RE.match(name)
    if match:
        return match.group(1), match.group(2)
    return None


def parts(name):
    """Every part of a build name, for `europa id --parse`."""
    match = _composite(name)
    if match:
        return {"initials": match.group(1), "date": match.group(2), "branch": match.group(3),
                "number": match.group(4), "slug": match.group(5)}
    match = LEGACY_RE.match(name)
    if match:
        return {"number": match.group(1), "slug": match.group(2)}
    return None


def sort_key(name):
    """Oldest first. Legacy numbers predate every composite id; composite ids order by date, then
    who, then branch, then number -- folder order is no longer chronological."""
    match = _composite(name)
    if match:
        return (1, match.group(2), match.group(1), match.group(3), int(match.group(4)))
    match = LEGACY_RE.match(name)
    if match:
        return (0, "", "", "", int(match.group(1)))
    return (2, "", "", name, 0)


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
