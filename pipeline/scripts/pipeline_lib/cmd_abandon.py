"""abandon [build] [--dry-run] [--keep <path>]... [--include-shared] | abandon <version> -- stop a
build, or a version, for good, keeping its record.

The documents stay: they are the record of what was tried and why it stopped. The code goes back
to how it was before the build began, as a new change on top of history rather than a rewrite of
it, so nothing pushed is disturbed and every line removed can still be recovered from git.

On a team, a file a teammate also changed since the build began is shared: rolling it back would
undo their work too. Shared files are kept unless --include-shared says otherwise.

A version is abandoned once each of its unfinished builds has been: the builds roll back their
own code, and the version is then closed so its branch can start another.
"""

import subprocess

import os

from . import cmd_index, layout, model, state, versions


def run(args, out):
    root = layout.repo_root()
    dry_run = "--dry-run" in args
    include_shared = "--include-shared" in args
    keep = _flags(args, "--keep")
    wanted = _positional(args)

    if wanted and "/" not in wanted[0]:
        return _version(root, wanted[0], dry_run, out)
    build = wanted[0] if wanted else layout.current_build(root)
    path = layout.state_path(root, build)
    fm, body = state.read(path)

    if fm.get("status") == "abandoned":
        out.say("%s is already abandoned" % build)
        return 0
    if all(p in fm.get("signed_off", []) for p in model.PHASES):
        out.fail("%s is reviewed and complete; undo a finished build with a new build, "
                 "not by abandoning it" % build)
        return 1
    # The rollback is staged on top of the tree; uncommitted work would be mixed into it or lost.
    dirty = _git(root, "status", "--porcelain").strip()
    if dirty:
        out.fail("the working tree is not clean; commit or stash first, then abandon:")
        for line in dirty.split("\n")[:10]:
            out.fail("  %s" % line)
        return 1

    base = _base(root, path)
    if base is None:
        out.fail("cannot find the commit before %s began: its state file is not in git history"
                 % build)
        return 1
    head = _git(root, "rev-parse", "HEAD").strip()
    changes = _changes(root, base, head)
    kept = [(s, p) for s, p in changes if _is_documentation(p) or _kept(p, keep)]
    others = _not_this_builds(root, base, head, fm.get("owner", ""))
    shared = [(s, p) for s, p in changes if (s, p) not in kept and p in others]
    if not include_shared:
        kept += shared
    rolled = [(s, p) for s, p in changes if (s, p) not in kept]

    out.say("%s began after %s" % (build, base[:12]))
    for status, p in kept:
        if (status, p) in shared:
            out.say("  shared    %s %s  (also changed by work not in this build; kept -- ask)"
                    % (status, p))
        else:
            out.say("  keep      %s %s" % (status, p))
    for status, p in rolled:
        out.say("  roll back %s %s%s" % (status, p, "  (shared)" if (status, p) in shared else ""))
    if not changes:
        out.say("  nothing changed since the build began")
    if dry_run:
        out.say("dry run: nothing changed")
        return 0

    added = [p for s, p in rolled if s == "A"]
    restored = [p for s, p in rolled if s != "A"]
    if added:
        _git(root, "rm", "-q", "--", *added)
    if restored:
        _git(root, "checkout", base, "--", *restored)

    fm["status"] = "abandoned"
    fm["next"] = "none: abandoned; the reason is under What changed during the build"
    fm["rolled_back"] = "%s..%s" % (base, head)
    state.touch(fm)
    state.write(path, fm, body)
    out.say("updated %s" % layout.rel(root, path))
    for changed in cmd_index.refresh(root, layout.split(build)[0]):
        out.say("updated %s" % changed)

    out.say("abandoned %s; rolled back %d file%s, kept %d"
            % (build, len(rolled), "" if len(rolled) == 1 else "s", len(kept)))
    out.say("recorded rolled_back: %s..%s (recover a file with: git checkout %s -- <path>)"
            % (base[:12], head[:12], head[:12]))
    out.say("next: write why under What changed during the build, then check and commit")
    return 0


def _version(root, version, dry_run, out):
    path = layout.version_path(root, version)
    if not os.path.exists(path):
        out.fail("no version %s" % version)
        return 1
    fm, body = state.read(path)
    if fm.get("status") == "abandoned":
        out.say("version %s is already abandoned" % version)
        return 0
    if "publish" in fm.get("signed_off", []):
        out.fail("version %s is approved for go-live; take it back with a new version, not by "
                 "abandoning it" % version)
        return 1
    builds = layout.states(root)
    unfinished = [b for b in versions.members(builds, version)
                  if versions.is_unfinished(builds[b])]
    if unfinished:
        out.fail("abandon each unfinished build first, so its code is rolled back: %s"
                 % ", ".join("pipeline abandon %s" % b for b in unfinished))
        return 1
    if dry_run:
        out.say("dry run: version %s would be marked abandoned" % version)
        return 0
    fm["status"] = "abandoned"
    fm["next"] = "none: abandoned; say why in the edit log"
    state.touch(fm)
    state.write(path, fm, body)
    out.say("updated %s" % layout.rel(root, path))
    out.say("abandoned version %s; branch %s can start another" % (version, fm.get("branch")))
    return 0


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
    skip = {i + 1 for i, a in enumerate(args) if a == "--keep"}
    return [a for i, a in enumerate(args) if not a.startswith("-") and i not in skip]
