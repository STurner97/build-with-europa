"""status [version | build] [--all] -- the resume question, answered in one call.

Branch -> Version -> Builds, as a tree. --all reads every branch this clone knows, through git,
so a version stalled on a branch nobody has checked out still shows.
"""

import os

from . import gitread, layout, model, state, versions


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    if "--all" in args:
        return _all_branches(root, out)
    if wanted:
        return _detail(root, wanted[0], out)

    found = layout.version_states(root)
    if not found:
        out.say("no versions yet. start one with: pipeline version new <name>")
        return 0
    builds = layout.states(root)
    branch = layout.current_branch(root)
    here = [v for v in found if found[v].get("branch") == branch]
    elsewhere = [v for v in found if v not in here]
    out.say("branch %s" % (branch or "(detached)"))
    for version in here:
        _tree(root, version, found[version], builds, out)
    if not here:
        out.say("  no version on this branch: pipeline version new <name>")
    finished = [v for v in elsewhere if "live" in found[v].get("signed_off", [])
                or found[v].get("status") == "abandoned"]
    for version in [v for v in elsewhere if v not in finished]:
        out.say("from branch %s (merged in)" % found[version].get("branch", "?"))
        _tree(root, version, found[version], builds, out)
    if finished:
        out.say("finished: %s" % ", ".join("%s (%s)" % (v, versions.state_word(found[v]))
                                          for v in finished))
    behind = [b for b, fm in builds.items() if str(fm.get("format", "1")) != str(model.FORMAT)]
    for build in behind:
        out.say("note: %s is written to format %s; upgrade it: pipeline format --upgrade"
                % (build, builds[build].get("format", "1")))
    if _old_builds(root):
        out.say("note: builds from before versions are in docs/development; move each into a "
                "version: pipeline format --upgrade <build> --version <name>")
    return 0


def _tree(root, version, fm, builds, out):
    out.say("  version %s · %s · %s" % (version, fm.get("type", "standard"),
                                        versions.state_word(fm)))
    out.say("    file: %s" % layout.rel(root, layout.version_path(root, version)))
    if fm.get("status") == "awaiting-signoff":
        out.say("    🚦 awaiting the developer's sign-off")
    out.say("    next: %s" % fm.get("next", ""))
    for build in [b for b in builds if layout.split(b)[0] == version]:
        bfm = builds[build]
        flag = "  🚦" if bfm.get("status") == "awaiting-signoff" else ""
        out.say("    %-34s %-15s %s%s" % (layout.split(build)[1], bfm.get("phase", "?"),
                                          versions.readiness(bfm), flag))
        if not versions.is_reviewed(bfm) and bfm.get("status") != "abandoned":
            out.say("      next: %s" % bfm.get("next", ""))


def _all_branches(root, out):
    """Every branch's versions, read from its tip: the team's picture, not this checkout's."""
    shown = 0
    for branch, sha in gitread.branches(root):
        found, builds = gitread.tree_at(root, sha)
        mine = {v: fm for v, fm in found.items() if fm.get("branch") in (
            branch, branch.split("/", 1)[-1])}
        if not mine:
            continue
        shown += 1
        out.say("%s (%s)" % (branch, sha[:7]))
        for version, fm in sorted(mine.items()):
            members = [b for b in builds if layout.split(b)[0] == version]
            reviewed = sum(1 for b in members if versions.is_reviewed(builds[b]))
            out.say("  version %s · %s · %s · %d of %d builds reviewed"
                    % (version, fm.get("type", "standard"), versions.state_word(fm), reviewed,
                       len(members)))
            for build in members:
                if not versions.is_reviewed(builds[build]):
                    out.say("    %-32s %s · updated %s" % (
                        layout.split(build)[1], versions.readiness(builds[build]),
                        builds[build].get("updated", "?")))
    if not shown:
        out.say("no versions on any branch this clone knows; git fetch to see teammates'")
    return 0


def _detail(root, target, out):
    path = layout.state_path(root, target) if "/" in target else layout.version_path(root, target)
    if not os.path.exists(path):
        out.fail("no such version or build: %s" % target)
        return 1
    fm, body = state.read(path)
    keys = (model.REQUIRED_KEYS + model.OPTIONAL_KEYS if "/" in target else
            model.VERSION_REQUIRED_KEYS + model.VERSION_OPTIONAL_KEYS)
    for key in keys:
        if key in fm and fm[key]:
            value = fm[key]
            out.say("%-11s %s" % (key + ":", ", ".join(value) if isinstance(value, list) else value))
    out.say("")
    out.say("file: %s" % layout.rel(root, path))
    if "/" in target:
        out.say("documents:")
        for phase in model.PHASES:
            doc = layout.phase_path(root, target, phase)
            mark = "x" if os.path.exists(doc) else " "
            signed = " (signed off)" if phase in fm.get("signed_off", []) else ""
            out.say("  [%s] %s%s" % (mark, layout.rel(root, doc), signed))
    questions = state.open_questions(body)
    if questions:
        out.say("")
        out.say("open questions: %s" % ", ".join(sorted(questions)))
    return 0


def _old_builds(root):
    dev = layout.dev_root(root)
    if not os.path.isdir(dev):
        return False
    return any(os.path.isfile(os.path.join(dev, n, "0-build.md")) for n in os.listdir(dev))
