"""version <v> -- the builds that go live together: who is in, how ready each is, and whether the
commit that would go live is safe to put live.

Creates the version's document, refreshes its members list, then runs the go-live precheck
against the tip of the brief's main branch, the commit the go-live would put live.
"""

import os
import re

from . import cmd_check, docs, gitread, layout, state, versions

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
MEMBERS_OPEN = "<!-- pipeline:members -->"
MEMBERS_CLOSE = "<!-- /pipeline:members -->"


def run(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    if len(wanted) != 1:
        out.usage("version <version>")
        return 2
    version = wanted[0]
    if not NAME_RE.match(version):
        out.fail("a version is letters, digits and . _ + - only: %r" % version)
        return 1

    root = layout.repo_root()
    builds = layout.states(root)
    names = versions.members(builds, version)
    if not names:
        out.fail("no unfinished build records version: %s" % version)
        return 1

    path = layout.version_path(root, version)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(docs.template("version.md", {"VERSION": version}))
        out.say("created %s" % os.path.relpath(path, root))
    _write_members(path, names, builds)

    for build in names:
        out.say("  %-45s %s" % (build, versions.readiness(builds[build])))

    commit, label = golive_commit(root)
    if not commit:
        out.fail("no commit to go live yet")
        return 1
    out.say("go-live commit: %s (%s); git fetch first: this reads the local branch"
            % (commit[:7], label))
    with open(path, encoding="utf-8") as fh:
        document = state.strip_comments(fh.read())
    problems = versions.precheck(version, builds, gitread.builds_at(root, commit), document,
                                 commit[:7])
    for code, message in problems:
        out.fail("  %s  %s" % (code, message))
    if problems:
        return 1
    out.say("precheck clean: version %s can go live" % version)
    return 0


def golive_commit(root):
    """The tip of the brief's main branch, else HEAD, and which it was."""
    main = cmd_check.brief_facts(root).get("main", "").strip()
    if main and not cmd_check._blank(main):
        tip = gitread.read(root, "rev-parse", "--verify", "--quiet", "%s^{commit}" % main,
                           tolerate_failure=True).strip()
        if tip:
            return tip, "tip of %s" % main
    return gitread.read(root, "rev-parse", "HEAD", tolerate_failure=True).strip(), "HEAD"


def _write_members(path, names, builds):
    """Refresh the generated list between the fences, leaving every other word alone."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    lines = ["- [%s](../%s/0-build.md) — %s" % (b, b, versions.readiness(builds[b]))
             for b in names]
    region = "%s\n%s\n%s" % (MEMBERS_OPEN, "\n".join(lines), MEMBERS_CLOSE)
    text, present = docs.replace_region(text, MEMBERS_OPEN, MEMBERS_CLOSE, region)
    if present:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
