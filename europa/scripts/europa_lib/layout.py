"""Where everything lives. The only module that knows the directory shape.

A build made of iterations is a folder holding its own state, scope and publish documents, and one
folder per iteration holding that iteration's state, design, code and review documents:

    docs/development/2026-10-07.teacher-dashboard.deep-insights/
        0-build.md  1-scope.md  5-publish.md
        01-slt-oversight/
            0-iteration.md  2-design.md  3-code.md  4-review.md

An old flat build is one folder with every phase document in it. Which kind a build is comes from
the format: in its state file, the version of Europa's rules it was made under (see model.py), not
from its name: the name is only a name.
"""

import os
import subprocess

from . import build_id


class LayoutError(Exception):
    pass


def repo_root(start=None):
    """The git work tree. Europa is repo-scoped because sign-off tags and check belong in CI."""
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


def build_dir(root, build):
    return os.path.join(dev_root(root), build)


def state_path(root, build):
    return os.path.join(build_dir(root, build), "0-build.md")


def is_nested(root, build):
    """A build made of iterations, as opposed to an old flat build, by its state file's format.
    A build whose state file cannot be read is treated as flat; check reports the file (C1)."""
    from . import model, state
    try:
        fm, _ = state.read(state_path(root, build))
    except (OSError, state.StateError):
        return False
    return model.has_iterations(fm)


def is_lite(root, build):
    """A lite build: one piece of work, every phase in one folder (plans/lite-builds.md)."""
    from . import model, state
    try:
        fm, _ = state.read(state_path(root, build))
    except (OSError, state.StateError):
        return False
    return model.is_lite(fm)


def iteration_dir(root, build, iteration):
    return os.path.join(build_dir(root, build), iteration)


def iteration_state_path(root, build, iteration):
    return os.path.join(iteration_dir(root, build, iteration), "0-iteration.md")


def iterations(root, build):
    """Every iteration folder in a build, in number order. A flat build has none."""
    if not is_nested(root, build):
        return []
    folder = build_dir(root, build)
    if not os.path.isdir(folder):
        return []
    found = [n for n in os.listdir(folder)
             if build_id.is_iteration(n) and os.path.isdir(os.path.join(folder, n))]
    return sorted(found, key=lambda n: (build_id.iteration_number(n), n))


def current_iteration(root, build):
    """The iteration in progress, as the build's state file names it, or None."""
    from . import state
    fm, _ = state.read(state_path(root, build))
    name = (fm.get("iteration") or "").strip()
    return name or None


def flat_only(root, build, command):
    """Refuse a command that does not handle builds made of iterations yet."""
    if is_nested(root, build):
        raise LayoutError("%s does not handle builds made of iterations yet (%s); this part of "
                          "europa is still being built" % (command, build))


def phase_path(root, build, phase):
    """A phase's document. A build written before a phase was renamed keeps its old document."""
    path = os.path.join(build_dir(root, build), "%s.md" % phase)
    if not os.path.exists(path):
        from . import model
        for old in model.renamed_from(phase):
            legacy = os.path.join(build_dir(root, build), "%s.md" % old)
            if os.path.exists(legacy):
                return legacy
    return path


def phase_title(path):
    """What navigation calls a phase document: its old title if it kept an old name."""
    from . import model
    name = os.path.basename(path)[:-len(".md")]
    return model.RENAMED_TITLES.get(name) or model.PHASE_TITLES[model.canonical(name)]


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


def has_builds(root):
    """The hook's cheap test. No builds means europa is not in play here."""
    return bool(builds(root))


def build_arg(root, build):
    """" <build>" when a command run with no build named, from the repo root, would not find this
    one -- several builds in progress -- else "". Every next command a command prints carries it,
    so the hint works as printed."""
    try:
        return "" if current_build(root, start=root) == build else " " + build
    except LayoutError:
        return " " + build


def current_build(root, start=None):
    """The build being worked on: the one the cwd sits in (an iteration's folder counts as its
    build's), else the only unfinished one -- or, with teammates' builds merged in, the only
    unfinished one this developer owns. Several builds may be in progress at once; then the
    command has to be told which."""
    start = os.path.abspath(start or os.getcwd())
    dev = os.path.abspath(dev_root(root))
    if start.startswith(dev + os.sep):
        name = start[len(dev) + 1:].split(os.sep)[0]
        if build_id.is_build(name):
            return name

    from . import model, nested, state
    live, mine = [], []
    me = current_user(root)
    # an adopted build's work is done: it waits to go live with the build that adopted it
    waiting = nested.adopters(root)
    for build in builds(root):
        if build in waiting:
            continue
        try:
            fm, _ = state.read(state_path(root, build))
        except (OSError, state.StateError):
            continue
        if not model.finished(fm) and fm.get("status") != "abandoned":
            live.append(build)
            if me and fm.get("owner") == me:
                mine.append(build)
    if len(live) == 1:
        return live[0]
    if len(mine) == 1:
        return mine[0]
    if not live:
        done = builds(root)
        if done:
            raise LayoutError("every build is finished (%s); name one, or start one with: "
                              "europa new <slug>" % ", ".join(done))
        raise LayoutError("no builds yet; start one with: europa new <slug>")
    raise LayoutError("several builds in progress: %s. Name the one you mean as the command's "
                      "build argument (europa status <build>, europa check <build>, europa suggest "
                      "--build <build>, europa evidence --build <build> <command>), or run the "
                      "command from inside the build's folder"
                      % ", ".join(live))
