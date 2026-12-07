"""abandon [build] [--iteration <name>] [--dry-run] [--keep <path>]... [--include-shared] -- stop a
build, or one iteration of a build, for good, keeping its record.

The documents stay: they are the record of what was tried and why it stopped. The code goes back
to how it was before the build (or the iteration) began, as a new change on top of history rather
than a rewrite of it, so nothing pushed is disturbed and every line removed can still be recovered
from git.

On a team, a file a teammate also changed since the build began is shared: rolling it back would
undo their work too. Shared files are kept unless --include-shared says otherwise.

An abandoned iteration meets nothing: what it took must move to another iteration, or out of the
scope by amendment, before the build can publish (C27).
"""

import subprocess

from . import cmd_index, cmd_new, layout, model, nested, state

VALUED = ("--keep", "--iteration")


def run(args, out):
    root = layout.repo_root()
    dry_run = "--dry-run" in args
    include_shared = "--include-shared" in args
    keep = _flags(args, "--keep")
    iteration = (_flags(args, "--iteration") or [None])[0]
    wanted = _positional(args)

    build = wanted[0] if wanted else layout.current_build(root)
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    of_iterations = model.has_iterations(fm)
    if iteration and not of_iterations:
        out.fail("%s is an old flat build: it has no iterations to abandon" % build)
        return 1

    if fm.get("status") == "abandoned":
        out.say("%s is already abandoned" % build)
        return 0
    if model.finished(fm):
        out.fail("%s is complete and tagged; undo a finished build with a new build, "
                 "not by abandoning it" % build)
        return 1
    if iteration:
        return _iteration(root, build, fm, body, iteration, keep, include_shared, dry_run, out)
    if _dirty(root, out):
        return 1

    base = _base(root, path)
    if base is None:
        out.fail("cannot find the commit before %s began: its state file is not in git history"
                 % build)
        return 1
    done = _roll_back(root, build, base, fm.get("owner", ""), keep, include_shared, dry_run, out)
    if done is None:
        return 0
    head, rolled, kept = done

    fm["status"] = "abandoned"
    fm["next"] = "none: abandoned; the reason is under What changed during the build"
    fm["rolled_back"] = "%s..%s" % (base, head)
    closing = nested.unfinished(root, build) if of_iterations else []
    if of_iterations:
        # the iteration in progress stops with its build
        for name in closing:
            ipath = layout.iteration_state_path(root, build, name)
            ifm, ibody = state.read(ipath)
            ifm["status"] = "abandoned"
            ifm["next"] = "none: abandoned with the build"
            state.touch(ifm)
            state.write(ipath, ifm, ibody)
        fm["iteration"] = ""
    state.touch(fm)
    state.write(path, fm, body)
    # the last time: index skips abandoned builds and iterations
    if of_iterations:
        cmd_index.refresh_nested(root, build, fm, body, closing)
    else:
        cmd_index.refresh_navs(root, build, fm, body)
    cmd_index.run([], cmd_new._quiet(out))

    _report(out, build, base, head, rolled, kept)
    out.say("next: write why under What changed during the build, then check and commit")
    return 0


def _iteration(root, build, fm, body, given, keep, include_shared, dry_run, out):
    """Abandon one iteration: roll back the code changed since it began, and free the build."""
    names = layout.iterations(root, build)
    matches = [n for n in names if n == given or n.split("-", 1)[0] == given]
    if len(matches) != 1:
        out.fail("no iteration %s in %s (have: %s)" % (given, build, ", ".join(names) or "none"))
        return 1
    name = matches[0]
    ipath = layout.iteration_state_path(root, build, name)
    ifm, ibody = state.read(ipath)
    if ifm.get("status") == "abandoned":
        out.say("%s is already abandoned" % name)
        return 0
    if "4-review" in ifm.get("signed_off", []):
        out.fail("%s passed review; undo finished work with a new iteration, not by abandoning "
                 "it" % name)
        return 1
    if _dirty(root, out):
        return 1
    base = _base(root, ipath)
    if base is None:
        out.fail("cannot find the commit before %s began: its state file is not in git history"
                 % name)
        return 1
    done = _roll_back(root, name, base, fm.get("owner", ""), keep, include_shared, dry_run, out)
    if done is None:
        return 0
    head, rolled, kept = done

    ifm["status"] = "abandoned"
    ifm["next"] = "none: abandoned; the reason is under What changed during the iteration"
    ifm["rolled_back"] = "%s..%s" % (base, head)
    state.touch(ifm)
    state.write(ipath, ifm, ibody)
    takes = ifm.get("takes", [])
    if nested.current(fm) == name:
        fm["iteration"] = ""
    fm["status"] = "in-progress"
    fm["next"] = "start the next iteration (europa iteration new <slug>)%s" % (
        "; it must take %s, or the scope moves them to Won't-have" % ", ".join(takes)
        if takes else "")
    state.touch(fm)
    state.write(layout.state_path(root, build), fm, body)
    cmd_index.refresh_nested(root, build, fm, body, [name])  # the last time for this iteration
    cmd_index.run([], cmd_new._quiet(out))

    _report(out, name, base, head, rolled, kept)
    if takes:
        out.say("%s now met by nothing: another iteration takes %s, or the scope is amended to "
                "move %s to Won't-have, before publish (C27)"
                % (", ".join(takes), "them" if len(takes) > 1 else "it",
                   "them" if len(takes) > 1 else "it"))
    out.say("next: write why under What changed during the iteration, then check and commit")
    return 0


def _dirty(root, out):
    # The rollback is staged on top of the tree; uncommitted work would be mixed into it or lost.
    dirty = _git(root, "status", "--porcelain").strip()
    if dirty:
        out.fail("the working tree is not clean; commit or stash first, then abandon:")
        for line in dirty.split("\n")[:10]:
            out.fail("  %s" % line)
    return bool(dirty)


def _roll_back(root, what, base, owner, keep, include_shared, dry_run, out):
    """List, and unless dry_run stage, the rollback of everything changed since base except
    documentation, kept paths and shared files. (head, rolled, kept), or None for a dry run."""
    head = _git(root, "rev-parse", "HEAD").strip()
    changes = _changes(root, base, head)
    kept = [(s, p) for s, p in changes if _is_documentation(p) or _kept(p, keep)]
    others = _not_this_builds(root, base, head, owner)
    shared = [(s, p) for s, p in changes if (s, p) not in kept and p in others]
    if not include_shared:
        kept += shared
    rolled = [(s, p) for s, p in changes if (s, p) not in kept]

    out.say("%s began after %s" % (what, base[:12]))
    for status, p in kept:
        if (status, p) in shared:
            out.say("  shared    %s %s  (also changed by work not in this build; kept -- ask)"
                    % (status, p))
        else:
            out.say("  keep      %s %s" % (status, p))
    for status, p in rolled:
        out.say("  roll back %s %s%s" % (status, p, "  (shared)" if (status, p) in shared else ""))
    if not changes:
        out.say("  nothing changed since %s began" % what)
    if dry_run:
        out.say("dry run: nothing changed")
        return None

    added = [p for s, p in rolled if s == "A"]
    restored = [p for s, p in rolled if s != "A"]
    if added:
        _git(root, "rm", "-q", "--", *added)
    if restored:
        _git(root, "checkout", base, "--", *restored)
    return head, rolled, kept


def _report(out, what, base, head, rolled, kept):
    out.say("abandoned %s; rolled back %d file%s, kept %d"
            % (what, len(rolled), "" if len(rolled) == 1 else "s", len(kept)))
    out.say("recorded rolled_back: %s..%s (recover a file with: git checkout %s -- <path>)"
            % (base[:12], head[:12], head[:12]))


def _base(root, state_file):
    """The commit before the build began: the parent of the commit that added its state file."""
    found = subprocess.run(
        ["git", "-C", root, "log", "--diff-filter=A", "--format=%H", "--", state_file],
        capture_output=True, text=True)
    commits = found.stdout.split()
    if found.returncode != 0 or not commits:
        return None
    parent = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", commits[-1] + "^"],
                            capture_output=True, text=True)
    if parent.stdout.strip():
        return parent.stdout.strip()
    # begun in the repository's first commit: before it there was nothing
    return _git(root, "hash-object", "-t", "tree", "/dev/null").strip()


def _changes(root, base, head):
    """(status, path) for every file changed since base. Renames as delete plus add, so a renamed
    file goes back under its old name."""
    raw = _git(root, "diff", "--name-status", "--no-renames", "-z", base, head).split("\0")
    pairs = [p for p in raw if p]
    return [(pairs[i][0], pairs[i + 1]) for i in range(0, len(pairs) - 1, 2)]


def _not_this_builds(root, base, head, owner):
    """Paths changed since base by work that is not this build's: commits merged in from another
    branch (off the first-parent line), or made by someone other than the build's owner."""
    ours = subprocess.run(
        ["git", "-C", root, "rev-list", "--first-parent", "%s..%s" % (base, head)],
        capture_output=True, text=True)
    if ours.returncode != 0:  # begun in the first commit: base is the empty tree, not a commit
        return set()
    first_parent = set(ours.stdout.split())
    log = _git(root, "log", "--no-merges", "--format=%H%x09%an", "%s..%s" % (base, head))
    paths = set()
    for line in log.splitlines():
        sha, _, author = line.partition("\t")
        if sha not in first_parent or (owner and author.replace(",", " ") != owner):
            paths |= set(_git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root",
                              sha).split("\n")) - {""}
    return paths


def _is_documentation(path):
    return path.startswith("docs/") or path.endswith(".md")


def _kept(path, keep):
    return any(path == k.rstrip("/") or path.startswith(k.rstrip("/") + "/") for k in keep)


def _git(root, *argv):
    return subprocess.run(["git", "-C", root] + list(argv),
                          capture_output=True, text=True, check=True).stdout


def _flags(args, name):
    return [args[i + 1] for i, a in enumerate(args) if a == name and i + 1 < len(args)]


def _positional(args):
    skip = {i + 1 for i, a in enumerate(args) if a in VALUED}
    return [a for i, a in enumerate(args) if not a.startswith("-") and i not in skip]
