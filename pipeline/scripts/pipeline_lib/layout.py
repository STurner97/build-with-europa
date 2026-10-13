"""Where everything lives. The only module that knows the directory shape.

One build, one folder: every document in a build is a sibling of every other, so links are bare
filenames and nothing has to compute a path to reach them.
"""

import os
import re
import subprocess

BUILD_RE = re.compile(r"^(\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)$")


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


def build_dir(root, build):
    return os.path.join(dev_root(root), build)


def state_path(root, build):
    return os.path.join(build_dir(root, build), "0-build.md")


def phase_path(root, build, phase):
    return os.path.join(build_dir(root, build), "%s.md" % phase)


def builds(root):
    """Every build id, ordered by number."""
    dev = dev_root(root)
    if not os.path.isdir(dev):
        return []
    found = [n for n in os.listdir(dev) if BUILD_RE.match(n) and os.path.isdir(os.path.join(dev, n))]
    return sorted(found)


def next_number(root):
    existing = [int(BUILD_RE.match(b).group(1)) for b in builds(root)]
    return "%02d" % (max(existing) + 1 if existing else 1)


def has_builds(root):
    """The hook's cheap test. No builds means pipeline is not in play here."""
    return bool(builds(root))


def current_build(root, start=None):
    """The build being worked on: the one the cwd sits in, else the only unfinished one."""
    start = os.path.abspath(start or os.getcwd())
    dev = os.path.abspath(dev_root(root))
    if start.startswith(dev + os.sep):
        name = start[len(dev) + 1:].split(os.sep)[0]
        if BUILD_RE.match(name):
            return name

    from . import model, state
    live = []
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
    if len(live) == 1:
        return live[0]
    if not live:
        done = builds(root)
        if done:
            raise LayoutError("every build is finished (%s); name one, or start one with: "
                              "pipeline new <slug>" % ", ".join(done))
        raise LayoutError("no builds yet; start one with: pipeline new <slug>")
    raise LayoutError("several builds in progress (%s); name the one you mean" % ", ".join(live))
