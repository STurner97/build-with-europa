"""Read-only git, for the commands that suggest a commit and must never make one.

Every call goes through `read`, which refuses any git subcommand that is not on the allow-list.
Pipeline suggests commits; the developer makes them. The allow-list, and a test that tries to
get past it, are what keep that true.
"""

import os
import subprocess

from . import build_id, layout, state

READ_ONLY = ("status", "log", "diff", "rev-parse", "show", "ls-tree")


class NotReadOnly(Exception):
    pass


def read(root, *argv, tolerate_failure=False):
    """stdout of a read-only git command. With tolerate_failure, a failing command (a `log` in a
    repository with no commits yet) reads as empty instead of raising."""
    if not argv or argv[0] not in READ_ONLY:
        raise NotReadOnly("pipeline only reads git here, so it will not run: git %s"
                          % " ".join(argv))
    found = subprocess.run(["git", "-C", root] + list(argv), capture_output=True, text=True)
    if found.returncode != 0:
        if tolerate_failure:
            return ""
        raise subprocess.CalledProcessError(found.returncode, argv, found.stdout, found.stderr)
    return found.stdout


def builds_at(root, commit):
    """{build: front matter} for every build whose state file is in `commit`.

    Reads the commit's own tree, so it answers "is this build's code on that branch" the same way
    after a merge, a squash or a rebase: ancestry and branch names do not survive the last two.
    """
    prefix = os.path.relpath(layout.dev_root(root), root).replace(os.sep, "/") + "/"
    listed = read(root, "ls-tree", "--name-only", commit, prefix, tolerate_failure=True)
    found = {}
    for entry in listed.split("\n"):
        name = entry[len(prefix):] if entry.startswith(prefix) else ""
        if not build_id.is_build(name):
            continue
        where = os.path.relpath(layout.state_path(root, name), root).replace(os.sep, "/")
        text = read(root, "show", "%s:%s" % (commit, where), tolerate_failure=True)
        if text:
            found[name] = state.parse(text)[0]
    return found
