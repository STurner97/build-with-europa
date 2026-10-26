"""Where everything lives. The only module that knows the directory shape.

    docs/development/<version>/version.md
    docs/development/<version>/<NN>-<build-name>/0-build.md, 1-requirements.md ... 4-review.md

The tree is the hierarchy: Branch -> Version -> Builds. A build is named by its path under
docs/development, `<version>/<NN>-<build-name>`, so every document in a build is a sibling of
every other, links inside a build are bare filenames, and the version is always `../version.md`.
"""

import os
import re
import subprocess

NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
NAME_RE = re.compile(r"^%s$" % NAME)
BUILD_RE = re.compile(r"^(\d{2,})-(%s)$" % NAME)
VERSION_DOC = "version.md"


class LayoutError(Exception):
    pass


def repo_root(start=None):
    """The git work tree. Pipeline is repo-scoped because tags and check belong to the repo."""
    start = os.path.abspath(start or os.getcwd())
    try:
        out = subprocess.run(
            ["git", "-C", start, "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    path = start  # no git, so walk up for a .git directory anyway
    while True:
        if os.path.isdir(os.path.join(path, ".git")):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            raise LayoutError("not inside a git repository: %s" % start)
        path = parent


def dev_root(root):
    return os.path.join(root, "docs", "development")


def brief_path(root):
    return os.path.join(root, "docs", "project.md")


def rel(root, path):
    """A path as the developer reads it, from the repo root: what every 'created' line prints."""
    return os.path.relpath(path, root).replace(os.sep, "/")


# ---- versions

def version_dir(root, version):
    return os.path.join(dev_root(root), version)


def version_path(root, version):
    return os.path.join(version_dir(root, version), VERSION_DOC)


def versions(root):
    """Every version folder name, alphabetical. A version is a folder holding a version.md."""
    dev = dev_root(root)
    if not os.path.isdir(dev):
        return []
    return sorted(n for n in os.listdir(dev)
                  if NAME_RE.match(n) and os.path.isfile(os.path.join(dev, n, VERSION_DOC)))


def version_states(root):
    """{version: front matter} for every readable version.md."""
    from . import state
    found = {}
    for version in versions(root):
        try:
            found[version] = state.read(version_path(root, version))[0]
        except (OSError, state.StateError):
            continue
    return found


# ---- builds

def split(build):
    """(version, build folder) from a build's name, `<version>/<NN>-<build-name>`."""
    version, _, folder = build.partition("/")
    return version, folder


def is_build_folder(name):
    return bool(BUILD_RE.match(name))


def build_dir(root, build):
    return os.path.join(dev_root(root), *build.split("/"))


def state_path(root, build):
    return os.path.join(build_dir(root, build), "0-build.md")


def phase_path(root, build, phase):
    return os.path.join(build_dir(root, build), "%s.md" % phase)


def builds_in(root, version):
    """A version's builds, `<version>/<NN>-<name>`, in number order."""
    folder = version_dir(root, version)
    if not os.path.isdir(folder):
        return []
    names = [n for n in os.listdir(folder)
             if is_build_folder(n) and os.path.isfile(os.path.join(folder, n, "0-build.md"))]
    return ["%s/%s" % (version, n) for n in sorted(names, key=_number)]


def builds(root):
    """Every build in every version."""
    return [b for v in versions(root) for b in builds_in(root, v)]


def next_build(root, version, name):
    """The folder the next build in a version gets: one more than the highest number there."""
    taken = [_number(split(b)[1]) for b in builds_in(root, version)]
    return "%s/%02d-%s" % (version, max(taken) + 1 if taken else 1, name)


def _number(folder):
    match = BUILD_RE.match(folder)
    return int(match.group(1)) if match else 0


def states(root):
    """{build: front matter} for every readable state file in the working tree."""
    from . import state
    found = {}
    for build in builds(root):
        try:
            found[build] = state.read(state_path(root, build))[0]
        except (OSError, state.StateError):
            continue
    return found


def has_work(root):
    """The hook's cheap test. No versions means pipeline is not in play here."""
    return bool(versions(root))


# ---- who and where

def current_user(root):
    """Who is at the keyboard, as git knows them. Owners are recorded the same way."""
    found = subprocess.run(["git", "-C", root, "config", "user.name"],
                           capture_output=True, text=True)
    return found.stdout.strip().replace(",", " ")


def current_branch(root):
    found = subprocess.run(["git", "-C", root, "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True)
    return found.stdout.strip()


def in_progress(fm):
    """A version still being built or approved: not yet signed off for go-live, not abandoned."""
    return "publish" not in fm.get("signed_off", []) and fm.get("status") != "abandoned"


def open_versions(root, branch=None):
    """The in-progress versions, on one branch if named. There should be at most one per branch."""
    return [v for v, fm in version_states(root).items()
            if in_progress(fm) and (branch is None or fm.get("branch") == branch)]


def current_version(root, start=None):
    """The version being worked on: the one the cwd sits in, else this branch's in-progress
    version, else this branch's version still going live."""
    named = _from_cwd(root, start)
    if named:
        return named[0]
    branch = current_branch(root)
    found = version_states(root)
    mine = [v for v, fm in found.items() if fm.get("branch") == branch]
    for pool in ([v for v in mine if in_progress(found[v])],
                 [v for v in mine if found[v].get("status") != "abandoned"
                  and "live" not in found[v].get("signed_off", [])]):
        if len(pool) == 1:
            return pool[0]
        if len(pool) > 1:
            raise LayoutError("several versions are open on %s (%s); name the one you mean"
                              % (branch, ", ".join(pool)))
    if not found:
        raise LayoutError("no versions yet; start one with: pipeline version new <name>")
    raise LayoutError("no open version on branch %s; start one with: pipeline version new "
                      "<name>, or name one of: %s" % (branch or "(detached)", ", ".join(found)))


def current_build(root, start=None):
    """The build being worked on: the one the cwd sits in, else the only unfinished build in the
    current version."""
    named = _from_cwd(root, start)
    if named and len(named) > 1 and is_build_folder(named[1]):
        return "%s/%s" % (named[0], named[1])

    from . import state
    version = current_version(root, start)
    live = []
    for build in builds_in(root, version):
        try:
            fm, _ = state.read(state_path(root, build))
        except (OSError, state.StateError):
            continue
        if not is_finished(fm) and fm.get("status") != "abandoned":
            live.append(build)
    if len(live) == 1:
        return live[0]
    if not live:
        raise LayoutError("no build in progress in version %s; start one with: pipeline new "
                          "<build-name>" % version)
    raise LayoutError("several builds in progress in %s (%s); name the one you mean"
                      % (version, ", ".join(live)))


def is_finished(fm):
    from . import model
    return all(p in fm.get("signed_off", []) for p in model.PHASES)


def _from_cwd(root, start):
    start = os.path.abspath(start or os.getcwd())
    dev = os.path.abspath(dev_root(root))
    if not start.startswith(dev + os.sep):
        return []
    parts = start[len(dev) + 1:].split(os.sep)
    return parts if NAME_RE.match(parts[0]) and os.path.isfile(
        os.path.join(dev, parts[0], VERSION_DOC)) else []
