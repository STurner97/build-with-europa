"""update [--check] -- is a newer Europa available upstream? Run before `new`; it never pulls.

It works on Europa's own checkout, found from this file's path, never the project or the cwd.
It fetches the upstream of the checked-out branch, which changes only remote-tracking refs, then
reports how far HEAD is behind and ahead and lists the newer commits. It prints the pull command
only when a fast-forward is safe: behind, nothing ahead, and a clean working tree. The agent
offers that command to the developer and runs it only on a yes (phases/scope.md).

Nothing here may stop a build: no git, no checkout, no upstream, no network or a slow remote
each print one line and exit 0.
"""

import os
import subprocess

# Where the checkout is looked for. Tests point it at a fixture.
CHECKOUT_FROM = os.path.dirname(os.path.realpath(__file__))
FETCH_SECONDS = 15
LOG_LIMIT = 20


class Skip(Exception):
    """A reason the check cannot run, printed as one line."""


def run(args, out):
    if any(arg != "--check" for arg in args):
        out.usage("update [--check]")
        return 2
    try:
        _check(out)
    except Skip as exc:
        out.say("europa update: %s; carrying on" % exc)
    except (OSError, subprocess.SubprocessError) as exc:
        out.say("europa update: the check failed (%s); carrying on" % _first_line(str(exc)))
    return 0


def _check(out):
    found = _git(CHECKOUT_FROM, "rev-parse", "--show-toplevel")
    root = found.stdout.strip()
    # A copy of Europa inside some other repository would otherwise report on that repository.
    if found.returncode != 0 or not os.path.isfile(os.path.join(root, "SKILL.md")):
        raise Skip("europa is not a git checkout of its own, so it cannot be checked")

    found = _git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if found.returncode != 0:
        raise Skip("the europa checkout has no upstream branch to compare with")
    upstream = found.stdout.strip()

    try:
        found = _git(root, "fetch", "-q", timeout=FETCH_SECONDS, env=_fetch_env(root))
    except subprocess.TimeoutExpired:
        raise Skip("could not reach the upstream (no answer in %d s)" % FETCH_SECONDS)
    if found.returncode != 0:
        raise Skip("could not reach the upstream (%s)" % _first_line(found.stderr))

    counts = _read(root, "rev-list", "--left-right", "--count", "HEAD...@{u}").split()
    ahead, behind = int(counts[0]), int(counts[1])
    head = _read(root, "rev-parse", "--short", "HEAD").strip()

    if not ahead and not behind:
        out.say("europa is up to date (%s)" % head)
        return

    if ahead and not behind:
        out.say("europa is %s ahead of %s (at %s): nothing to pull, no pull offered"
                % (_commits(ahead), upstream, head))
        return

    newer = _read(root, "log", "--oneline", "HEAD..@{u}").splitlines()
    if ahead:
        out.say("europa has diverged from %s: %s ahead and %s behind (at %s)"
                % (upstream, _commits(ahead), _commits(behind), head))
    else:
        out.say("europa is %s behind %s (at %s)" % (_commits(behind), upstream, head))
    out.say("newer commits:")
    for line in newer[:LOG_LIMIT]:
        out.say("  %s" % line)
    if len(newer) > LOG_LIMIT:
        out.say("  ... and %d more" % (len(newer) - LOG_LIMIT))

    if ahead:
        out.say("no pull offered: the checkout has commits of its own, so it cannot "
                "fast-forward. The developer settles it.")
        return
    dirty = _read(root, "status", "--porcelain").splitlines()
    if dirty:
        out.say("no pull offered until these local changes are committed or set aside:")
        for line in dirty:
            out.say("  %s" % line)
        return
    out.say("safe to fast-forward: the working tree is clean and nothing is ahead. "
            "If the developer agrees, run:")
    out.say("  git -C %s pull --ff-only" % root)


def _fetch_env(root):
    """No prompt may stall the fetch: git asks for no credentials, and ssh runs in batch mode
    unless the developer has set an ssh command of their own."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    own = _git(root, "config", "core.sshCommand").stdout.strip()
    if not env.get("GIT_SSH_COMMAND") and not own:
        env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
    return env


def _git(root, *args, timeout=None, env=None):
    return subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True,
                          timeout=timeout, env=env, stdin=subprocess.DEVNULL)


def _read(root, *args):
    found = _git(root, *args)
    if found.returncode != 0:
        raise Skip("git %s failed (%s)" % (args[0], _first_line(found.stderr)))
    return found.stdout


def _commits(count):
    return "%d commit%s" % (count, "" if count == 1 else "s")


def _first_line(text):
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    return lines[0] if lines else "no message"
