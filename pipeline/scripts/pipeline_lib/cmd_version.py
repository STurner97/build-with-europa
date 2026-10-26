"""version new <name> [--small] | version rename <new> [<version>] | version [show] [<version>]

A version is the body of work on a branch that goes live together. The developer names it -- the
branch name is the usual start, since its scope is not known yet -- and may rename it until it is
live. A branch has at most one version in progress; a version approved and waiting to go live may
sit beside it.
"""

import os

from . import cmd_check, cmd_index, docs, gates, gitread, layout, model, state, versions


def run(args, out):
    words = [a for a in args if not a.startswith("-")]
    action = words[0] if words and words[0] in ("new", "rename", "show") else "show"
    rest = words[1:] if words and words[0] in ("new", "rename", "show") else words
    root = layout.repo_root()
    if action == "new":
        if len(rest) != 1:
            out.usage("version new <name> [--small]")
            return 2
        return _new(root, rest[0], "--small" in args, out)
    if action == "rename":
        if len(rest) not in (1, 2):
            out.usage("version rename <new name> [<version>]")
            return 2
        return _rename(root, rest[1] if len(rest) == 2 else layout.current_version(root),
                       rest[0], out)
    return _show(root, rest[0] if rest else layout.current_version(root), out)


def _new(root, name, small, out):
    if not layout.NAME_RE.match(name):
        out.fail("a version name is lowercase words joined by hyphens: %r" % name)
        return 1
    branch = layout.current_branch(root)
    if not branch:
        out.fail("HEAD is detached: a version belongs to a branch, so check one out first")
        return 1
    already = layout.open_versions(root, branch)
    if already:
        out.fail("C27  branch %s already has version %s in progress; a branch holds one version "
                 "in progress at a time. Finish it (or approve it), or abandon it, first"
                 % (branch, already[0]))
        return 1
    taken = name_taken(root, name)
    if taken:
        out.fail(taken)
        return 1

    path = layout.version_path(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    step = "small" if small else "1-requirements"
    text = docs.template("version-small.md" if small else "version.md", {
        "VERSION": name,
        "BRANCH": branch,
        "FORMAT": str(model.FORMAT),
        "GATE": model.GATES["small" if small else "publish"],
        "NEXT": ("agree the requirements with the developer" if small else
                 "scope the first build: %s" % model.SKILLS["1-requirements"]),
        "DATE": state.today(),
    })
    fm, body = state.parse(text)
    owner = layout.current_user(root)
    if owner:
        fm["owner"] = owner
    state.write(path, fm, body)
    out.say("created %s (%s version on branch %s)"
            % (layout.rel(root, path), "small" if small else "standard", branch))
    if _scaffold_brief(root):
        out.say("created %s -- the project's facts go here, and pipeline reads them from here"
                % layout.rel(root, layout.brief_path(root)))
    cmd_index.refresh(root, name)
    out.say(gates.next_line(step).replace(" in a fresh session", ""))
    return 0


def name_taken(root, name):
    """Why a version name cannot be used, or empty. Names are the developer's, so they are checked
    against every branch this clone knows and every tag, not only this working tree."""
    if os.path.exists(layout.version_dir(root, name)):
        return "%s already exists" % layout.rel(root, layout.version_dir(root, name))
    if gitread.resolve(root, "refs/tags/v%s" % name):
        return "v%s is already tagged: a version that went live keeps its name" % name
    where = layout.rel(root, layout.version_path(root, name))
    for branch, sha in gitread.branches(root):
        if gitread.read(root, "ls-tree", "--name-only", sha, where, tolerate_failure=True).strip():
            return "branch %s already has a version named %s; choose another name" % (branch, name)
    return ""


def _rename(root, old, new, out):
    path = layout.version_path(root, old)
    if not os.path.exists(path):
        out.fail("no version %s" % old)
        return 1
    if not layout.NAME_RE.match(new):
        out.fail("a version name is lowercase words joined by hyphens: %r" % new)
        return 1
    fm, body = state.read(path)
    if "live" in fm.get("signed_off", []):
        out.fail("version %s is live and tagged v%s; a live version keeps its name" % (old, old))
        return 1
    taken = name_taken(root, new)
    if taken:
        out.fail(taken)
        return 1
    os.rename(layout.version_dir(root, old), layout.version_dir(root, new))
    path = layout.version_path(root, new)
    fm["version"] = new
    body = body.replace("# Version %s\n" % old, "# Version %s\n" % new, 1)
    state.touch(fm)
    state.write(path, fm, body)
    out.say("moved %s -> %s" % (layout.rel(root, layout.version_dir(root, old)),
                                layout.rel(root, layout.version_dir(root, new))))
    out.say("updated %s" % layout.rel(root, path))
    for changed in cmd_index.refresh(root, new):
        out.say("updated %s" % changed)
    out.say("renamed version %s -> %s" % (old, new))
    return 0


def _show(root, version, out):
    path = layout.version_path(root, version)
    if not os.path.exists(path):
        out.fail("no version %s" % version)
        return 1
    fm, _ = state.read(path)
    out.say("version %s · %s · branch %s · %s" % (version, fm.get("type", "standard"),
                                                  fm.get("branch", "?"), versions.state_word(fm)))
    out.say("file: %s" % layout.rel(root, path))
    for build, bfm in layout.states(root).items():
        if layout.split(build)[0] == version:
            out.say("  %-40s %s" % (layout.split(build)[1], versions.readiness(bfm)))
    with open(path, encoding="utf-8") as fh:
        document = state.strip_comments(fh.read())
    for code, message in versions.scope_open(document):
        out.say("  open scope: %s" % message)
    target = merge_target(root, version, fm)
    if target:
        out.say("merge into %s: git merge %s" % (cmd_check.main_branch(root) or "main", target[:12]))
    elif "publish" in fm.get("signed_off", []) and "live" not in fm.get("signed_off", []):
        out.say("approved at %s; commit the approval, then: pipeline version show"
                % fm.get("approved", "?")[:12])
    out.say("next: %s" % fm.get("next", ""))
    return 0


def merge_target(root, version, fm):
    """The commit to merge for an approved version: the developer's commit of the approval record,
    which carries everything approved and nothing after it. Empty until it is committed."""
    approved = (fm.get("approved") or "").strip()
    if not approved or "live" in fm.get("signed_off", []):
        return ""
    return gitread.first_commit_after(root, approved,
                                      layout.rel(root, layout.version_path(root, version)))


def _scaffold_brief(root):
    """A project with no brief gets an empty one now, so the conversation has somewhere to land."""
    path = layout.brief_path(root)
    if os.path.exists(path):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(docs.template("project.md", {"TITLE": os.path.basename(root)}))
    return True
