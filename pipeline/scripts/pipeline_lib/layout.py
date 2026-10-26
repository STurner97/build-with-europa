"""Where everything lives. The only module that knows the directory shape.

One build, one folder: every document in a build is a sibling of every other, so links are bare
filenames and nothing has to compute a path to reach them.
"""

import os
import subprocess

from . import build_id


class LayoutError(Exception):
    pass


def repo_root(start=None):
    """The git work tree. Pipeline is repo-scoped because sign-off tags and check belong in CI."""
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


def index_path(root):
    return os.path.join(dev_root(root), "README.md")


def versions_path(root):
    return os.path.join(dev_root(root), "VERSIONS.md")


def version_path(root, version):
    return os.path.join(dev_root(root), "versions", "%s.md" % version)


def build_dir(root, build):
    return os.path.join(dev_root(root), build)


def state_path(root, build):
    return os.path.join(build_dir(root, build), "0-build.md")


def phase_path(root, build, phase):
    return os.path.join(build_dir(root, build), "%s.md" % phase)


def builds(root):
    """Every build folder name, oldest first."""
    dev = dev_root(root)
    if not os.path.isdir(dev):
        return []
    found = [n for n in os.listdir(dev)
             if build_id.is_build(n) and os.path.isdir(os.path.join(dev, n))]
    return sorted(found, key=build_id.sort_key)


def current_user(root):
    """Who is at the keyboard, as git knows them. A build's owner is recorded the same way."""
    found = subprocess.run(["git", "-C", root, "config", "user.name"],
                           capture_output=True, text=True)
    return found.stdout.strip().replace(",", " ")


def states(root):
    """{build: front matter} for every readable state file in the working tree, oldest first."""
    from . import state
    found = {}
    for build in builds(root):
        try:
            found[build] = state.read(state_path(root, build))[0]
        except (OSError, state.StateError):
            continue
    return found


def has_builds(root):
    """The hook's cheap test. No builds means pipeline is not in play here."""
    return bool(builds(root))


def current_build(root, start=None):
    """The build being worked on: the one the cwd sits in, else the only unfinished one -- or,
    with teammates' builds merged in, the only unfinished one this developer owns."""
    start = os.path.abspath(start or os.getcwd())
    dev = os.path.abspath(dev_root(root))
    if start.startswith(dev + os.sep):
        name = start[len(dev) + 1:].split(os.sep)[0]
        if build_id.is_build(name):
            return name

    from . import model, state
    live, mine, waiting = [], [], set()
    me = current_user(root)
    for build in builds(root):
        try:
            fm, _ = state.read(state_path(root, build))
        except (OSError, state.StateError):
            continue
        # status signed-off means the CURRENT phase is signed off, not the build; a build is
        # finished only when every phase is
        finished = all(p in fm.get("signed_off", []) for p in model.PHASES)
        if not finished and fm.get("status") != "abandoned":
            live.append(build)
            if fm.get("status") == model.WAITING:
                waiting.add(build)
            if me and fm.get("owner") == me:
                mine.append(build)
    # a build waiting for its version is not being worked on, so it gives way to one that is
    for pool in (live, mine, [b for b in live if b not in waiting],
                 [b for b in mine if b not in waiting]):
        if len(pool) == 1:
            return pool[0]
    if not live:
        done = builds(root)
        if done:
            raise LayoutError("every build is finished (%s); name one, or start one with: "
                              "pipeline new <slug>" % ", ".join(done))
        raise LayoutError("no builds yet; start one with: pipeline new <slug>")
    raise LayoutError("several builds in progress (%s); name the one you mean" % ", ".join(live))
