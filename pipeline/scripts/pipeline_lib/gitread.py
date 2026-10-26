"""Read-only git, for the commands that suggest a commit and must never make one.

Every call goes through `read`, which refuses any git subcommand that is not on the allow-list.
Pipeline suggests commits; the developer makes them. The allow-list, and a test that tries to
get past it, are what keep that true.
"""

import os
import subprocess

from . import layout, state

READ_ONLY = ("status", "log", "diff", "rev-parse", "show", "ls-tree", "rev-list", "for-each-ref")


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


def is_ancestor(root, ancestor, commit):
    """Whether `ancestor` is in `commit`'s history. Read-only, so it goes through rev-list."""
    if not ancestor or not commit:
        return False
    found = read(root, "rev-list", "-n", "1", "%s..%s" % (commit, ancestor),
                 tolerate_failure=True)
    known = read(root, "rev-parse", "--verify", "--quiet", "%s^{commit}" % ancestor,
                 tolerate_failure=True)
    return bool(known.strip()) and not found.strip()


def resolve(root, ref):
    return read(root, "rev-parse", "--verify", "--quiet", "%s^{commit}" % ref,
                tolerate_failure=True).strip()


def tree_at(root, commit):
    """({version: front matter}, {build: front matter}) as they stand in `commit`'s own tree.

    Reading the commit, not ancestry, answers "is this work in what goes live" the same way after
    a merge, a squash or a rebase: ancestry and branch names do not survive the last two.
    """
    prefix = layout.rel(root, layout.dev_root(root)) + "/"
    listed = read(root, "ls-tree", "-r", "--name-only", commit, prefix, tolerate_failure=True)
    versions, builds = {}, {}
    for entry in listed.split("\n"):
        parts = entry[len(prefix):].split("/") if entry.startswith(prefix) else []
        if len(parts) == 2 and parts[1] == layout.VERSION_DOC and layout.NAME_RE.match(parts[0]):
            text = read(root, "show", "%s:%s" % (commit, entry), tolerate_failure=True)
            if text:
                versions[parts[0]] = state.parse(text)[0]
        elif len(parts) == 3 and parts[2] == "0-build.md" and layout.is_build_folder(parts[1]):
            text = read(root, "show", "%s:%s" % (commit, entry), tolerate_failure=True)
            if text:
                builds["%s/%s" % (parts[0], parts[1])] = state.parse(text)[0]
    return versions, builds


def builds_at(root, commit):
    return tree_at(root, commit)[1]


def branches(root):
    """[(branch, sha)] for every local branch and every remote-tracking branch, so a stalled
    version on a branch nobody has checked out still shows."""
    listed = read(root, "for-each-ref", "--format=%(refname:short) %(objectname)",
                  "refs/heads", "refs/remotes", tolerate_failure=True)
    found = []
    for line in listed.split("\n"):
        name, _, sha = line.strip().partition(" ")
        if name and sha and not name.endswith("/HEAD"):
            found.append((name, sha))
    return found


def first_commit_after(root, base, path):
    """The oldest commit after `base`, on the way to HEAD, that changed `path`, or empty.
    It is how the approval's own record is found once the developer has committed it."""
    listed = read(root, "log", "--reverse", "--ancestry-path", "--format=%H",
                  "%s..HEAD" % base, "--", path, tolerate_failure=True)
    return (listed.split() or [""])[0]


def went_live_at(root, target, main):
    """The commit on `main`'s first-parent line where `target` arrived: the merge, or `target`
    itself after a fast-forward. Empty if `target` is not in `main`."""
    if not is_ancestor(root, target, main):
        return ""
    listed = read(root, "rev-list", "--first-parent", "--reverse", "%s^..%s" % (target, main),
                  tolerate_failure=True).split()
    for commit in listed:
        if is_ancestor(root, target, commit):
            return commit
    return target
