"""version <v> [--rename <new>] -- the builds that go live together: who is in, how ready each is,
and whether the commit that would go live is safe to put live.

Creates the version's document, refreshes its members list, then runs the go-live precheck
against the tip of the brief's main branch, the commit the go-live would put live.

--rename gives a version its real name, usually the go-live date once it is known: every member's
version, the document and the links to it move together, so none is left naming the old one.
"""

import os
import re

from . import cmd_check, docs, gitread, layout, state, versions

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
MEMBERS_OPEN = "<!-- pipeline:members -->"
MEMBERS_CLOSE = "<!-- /pipeline:members -->"


def run(args, out):
    rename = None
    if "--rename" in args:
        i = args.index("--rename")
        rename = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    wanted = [a for a in args if not a.startswith("-")]
    if len(wanted) != 1 or rename == "":
        out.usage("version <version> [--rename <new name>]")
        return 2
    version = wanted[0]
    for name in (version, rename or version):
        if not NAME_RE.match(name):
            out.fail("a version is letters, digits and . _ + - only: %r" % name)
            return 1

    root = layout.repo_root()
    if rename:
        return _rename(root, version, rename, out)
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


def _rename(root, old, new, out):
    builds = layout.states(root)
    names = versions.members(builds, old)
    if not names:
        out.fail("no unfinished build records version: %s" % old)
        return 1
    taken = [b for b, fm in builds.items() if (fm.get("version") or "").strip() == new]
    if taken:
        out.fail("%s already names version %s; to move a build between versions, change its "
                 "version: instead" % (", ".join(taken), new))
        return 1
    if gitread.read(root, "rev-parse", "--verify", "--quiet", "refs/tags/v%s" % new,
                    tolerate_failure=True).strip():
        out.fail("v%s is already tagged: a published version is never reused" % new)
        return 1
    source, target = layout.version_path(root, old), layout.version_path(root, new)
    if os.path.exists(target):
        out.fail("%s already exists" % os.path.relpath(target, root))
        return 1

    for build in names:
        path = layout.state_path(root, build)
        fm, body = state.read(path)
        fm["version"] = new
        state.touch(fm)
        state.write(path, fm, body)
        out.say("%s: version %s -> %s" % (build, old, new))
    if os.path.exists(source):
        with open(source, encoding="utf-8") as fh:
            text = fh.read()
        # the title is the template's, naming the version; the developer's text is left alone
        text = re.sub(r"^# Version %s$" % re.escape(old), "# Version %s" % new, text, count=1,
                      flags=re.M)
        with open(target, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.remove(source)
        out.say("moved %s -> %s" % (os.path.relpath(source, root), os.path.relpath(target, root)))
        for build in names:
            _relink(root, build, old, new, out)
    out.say("renamed version %s -> %s" % (old, new))
    return 0


def _relink(root, build, old, new, out):
    """Links from a member's documents to the version document follow it to its new name."""
    folder = layout.build_dir(root, build)
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(folder, name)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        moved = text.replace("(../versions/%s.md)" % old, "(../versions/%s.md)" % new)
        if moved != text:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(moved)
            out.say("relinked %s" % os.path.relpath(path, root))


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
