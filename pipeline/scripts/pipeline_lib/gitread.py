"""Read-only git, for the commands that suggest a commit and must never make one.

Every call goes through `read`, which refuses any git subcommand that is not on the allow-list.
Pipeline suggests commits; the developer makes them. The allow-list, and a test that tries to
get past it, are what keep that true.
"""

import subprocess

READ_ONLY = ("status", "log", "diff", "rev-parse")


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
