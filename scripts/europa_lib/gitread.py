"""Read-only git, for the commands that suggest a commit and must never make one.

Every call goes through `read`, which refuses any git subcommand that is not on the allow-list.
Europa suggests commits; the developer makes them. The allow-list, and a test that tries to
get past it, are what keep that true.
"""

import os
import subprocess
import tempfile

READ_ONLY = ("status", "log", "diff", "rev-parse", "ls-files", "show")


class NotReadOnly(Exception):
    pass


def read(root, *argv, tolerate_failure=False):
    """stdout of a read-only git command. With tolerate_failure, a failing command (a `log` in a
    repository with no commits yet) reads as empty instead of raising."""
    if not argv or argv[0] not in READ_ONLY:
        raise NotReadOnly("europa only reads git here, so it will not run: git %s"
                          % " ".join(argv))
    found = subprocess.run(["git", "-C", root] + list(argv), capture_output=True, text=True)
    if found.returncode != 0:
        if tolerate_failure:
            return ""
        raise subprocess.CalledProcessError(found.returncode, argv, found.stdout, found.stderr)
    return found.stdout


def merge_text(ours, base, theirs, labels):
    """(three-way merge of three texts, whether it was clean), by `git merge-file -p`: it reads
    three scratch files and prints the result, touching no repository. Conflicts come back
    marked with labels (ours, base, theirs)."""
    with tempfile.TemporaryDirectory() as scratch:
        paths = []
        for name, text in zip(labels, (ours, base, theirs)):
            path = os.path.join(scratch, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            paths.append(path)
        argv = ["git", "merge-file", "-p"]
        for label in labels:
            argv += ["-L", label]
        found = subprocess.run(argv + paths, capture_output=True, text=True)
    if found.returncode < 0 or found.returncode > 127:
        raise subprocess.CalledProcessError(found.returncode, argv, found.stdout, found.stderr)
    return found.stdout, found.returncode == 0
