"""signoff [build] [--phase <name>] | signoff --version <v> -- the developer's act, recorded.

Refuses on any check failure, which is what makes "the documents match what was built"
structural instead of aspirational. --version signs off publish for every build in a version at
once, because they went live together.
"""

import os
import subprocess

from . import (cmd_check, cmd_index, cmd_new, cmd_suggest, cmd_version, gitread, layout, model,
               state, versions)


def run(args, out):
    root = layout.repo_root()
    version = _flag(args, "--version")
    if version:
        return _version(root, version, "--keep-name" in args, out)
    wanted = [a for a in args if not a.startswith("-")]
    named_phase = _flag(args, "--phase")

    build = wanted[0] if wanted else layout.current_build(root)
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    phase = named_phase or fm.get("phase")

    if phase not in model.PHASES:
        out.fail("%r is not a phase" % phase)
        return 1
    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned; there is nothing left to sign off" % build)
        return 1
    if fm.get("status") == "blocked":
        out.fail("build is blocked on %s; resolve it before signing off"
                 % (", ".join(fm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    shared = _shares_a_version(root, build, fm) if phase == "5-publish" else ""
    if shared:
        out.fail(shared)
        return 1

    signed = fm.get("signed_off", [])
    would_complete = all(p in set(signed) | {phase} for p in model.PHASES)

    problems = cmd_check.validate(root, build)
    if would_complete and phase not in signed and _goes_live(root):
        problems += _precheck_alone(root, build)
        named = (fm.get("version") or "").strip()
        if named and named != model.NO_VERSION and "--keep-name" not in args:
            problems += versions.working_name(named)
    if problems:
        out.fail("cannot sign off: %d problem%s" % (len(problems), "" if len(problems) == 1 else "s"))
        for code, message in problems:
            out.fail("  %s  %s" % (code, message))
        return 1

    # Development is signed off against a commit, so there must be one: a dirty tree would sign
    # off code nobody can check out again.
    accepting = phase == model.ACCEPT_PHASE and phase not in signed
    needs_commit = phase in model.CLEAN_TREE_PHASES and phase not in signed
    if (would_complete or needs_commit) and _refuse_dirty(
            root, "complete the build" if would_complete else "sign off %s" % phase,
            ["--build", build], out):
        return 1

    signer = _signer(root)
    _note_owner(build, fm, signer, out)

    if accepting:
        fm["accepted"] = _head(root)
        out.say("accepted: %s (the commit signed off)" % fm["accepted"][:12])

    if phase in signed:
        out.say("%s was already signed off" % phase)
    else:
        _record(fm, phase, signer)
        out.say("signed off %s" % phase)
    fm["status"] = "signed-off"

    if would_complete:
        _complete(root, [build], fm.get("version"), fm.get("stage", ""), out)
        fm["next"] = "build complete"
    else:
        remaining = [p for p in model.PHASES if p not in fm["signed_off"]]
        fm["next"] = "advance to %s" % remaining[0]
        out.say("next: pipeline phase %s" % remaining[0])
        # A phase boundary is a session boundary: the state file carries everything across, and a
        # fresh session is the only durable way onto the next phase's model.
        out.say("end this session; start %s in a fresh session: claude --model %s"
                % (remaining[0], model.PHASE_MODELS[remaining[0]]))

    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))  # status changed, so navigation is now stale
    return 0


def _version(root, version, keep_name, out):
    """Every member of a version signed off at once, and tagged on the commit that went live."""
    builds = layout.states(root)
    names = versions.members(builds, version)
    if not names:
        out.fail("no unfinished build records version: %s" % version)
        return 1
    path = layout.version_path(root, version)
    if not os.path.exists(path):
        out.fail("version %s has no document yet: pipeline version %s" % (version, version))
        return 1
    with open(path, encoding="utf-8") as fh:
        document = state.strip_comments(fh.read())

    commit, _ = cmd_version.golive_commit(root)
    problems = versions.precheck(version, builds, gitread.builds_at(root, commit), document,
                                 commit[:7])
    problems += versions.delivered(document)
    if _goes_live(root) and not keep_name:
        problems += versions.working_name(version)
    for build in names:
        problems += [(code, "%s: %s" % (build, message))
                     for code, message in cmd_check.validate(root, build)]
    if problems:
        out.fail("cannot sign off version %s: %d problem%s"
                 % (version, len(problems), "" if len(problems) == 1 else "s"))
        for code, message in problems:
            out.fail("  %s  %s" % (code, message))
        return 1
    if _refuse_dirty(root, "complete version %s" % version, [], out):
        return 1

    signer = _signer(root)
    for build in names:
        build_path = layout.state_path(root, build)
        fm, body = state.read(build_path)
        _note_owner(build, fm, signer, out)
        _record(fm, "5-publish", signer)
        fm["next"] = "build complete"
        state.touch(fm)
        state.write(build_path, fm, body)
        out.say("signed off 5-publish: %s" % build)
    _complete(root, names, version, builds[names[0]].get("stage", ""), out)
    cmd_index.run([], cmd_new._quiet(out))
    return 0


def _record(fm, phase, signer):
    signed = fm.get("signed_off", [])
    fm["signed_off"] = sorted(set(signed) | {phase}, key=model.phase_index)
    # who, from git rather than prose: documents name roles, but a team needs to know which
    # developer approved. A phase reopened and signed again keeps only its latest signer.
    others = [e for e in fm.get("signed_off_by", []) if not e.startswith(phase + "=")]
    fm["signed_off_by"] = others + ["%s=%s" % (phase, signer)]
    fm["status"] = "signed-off"


def _complete(root, builds, version, stage, out):
    """Tag every completed build, and the version if there is one, at HEAD."""
    main = cmd_check.brief_facts(root).get("main", "").strip()
    here = _branch(root)
    if main and not cmd_check._blank(main) and here != main:
        # tags belong on the commit that went live, which is on main once the build is merged
        out.say("note: the brief's main branch is %s but this is %s; the tags land here"
                % (main, here or "a detached HEAD"))
    tags = ["build/%s" % build for build in builds]
    version = (version or "").strip()
    if version and version != model.NO_VERSION:
        tags.append("v%s" % version)
    for tag in tags:
        if not _tag_exists(root, tag):
            subprocess.run(["git", "-C", root, "tag", tag], check=True)
            staged = stage and tag.startswith("v")
            out.say("tagged %s%s" % (tag, " (%s)" % stage if staged else ""))
    # git push sends no tags, and a pushed tag is not a GitHub Release; both have surprised
    # a developer looking for the version on the forge
    out.say("push the tags: git push %s %s" % (_remote(root, here), " ".join(tags)))
    out.say("tags are not releases: making a GitHub Release from a tag is the developer's act")


def _refuse_dirty(root, what, suggest_args, out):
    """True, having said why, when the tree is dirty: code nobody can check out again was not
    really signed off."""
    dirty = _dirty(root)
    if not dirty:
        return False
    out.fail("this would %s, but the working tree is not clean:" % what)
    for line in dirty.split("\n")[:10]:
        out.fail("  %s" % line)
    out.fail("nothing was recorded. The developer commits, then run signoff again:")
    out.fail("")
    cmd_suggest.run(suggest_args, out)
    return True


def _note_owner(build, fm, signer, out):
    owner = fm.get("owner", "")
    if owner and signer != owner:
        # the developer who owns a build signs every gate of it; say so rather than refuse, since
        # one person can have two git names
        out.say("note: %s is owned by %s but this sign-off is recorded as %s"
                % (build, owner, signer))


def _goes_live(root):
    """A deployed build goes live when publish completes; a distributable has no go-live."""
    return cmd_check.delivery(cmd_check.brief_facts(root)) == "deploy"


def _precheck_alone(root, build):
    publish = layout.phase_path(root, build, "5-publish")
    document = ""
    if os.path.exists(publish):
        with open(publish, encoding="utf-8") as fh:
            document = state.strip_comments(fh.read())
    commit, _ = cmd_version.golive_commit(root)
    return versions.precheck_alone(build, layout.states(root), gitread.builds_at(root, commit),
                                   document, commit[:7])


def _shares_a_version(root, build, fm):
    """Why this build's publish is not its own to sign off, or empty. A member signing off alone
    would tag the version before the rest of it went live."""
    version = (fm.get("version") or "").strip()
    if not version or version == model.NO_VERSION:
        return ""
    others = [b for b in versions.members(layout.states(root), version) if b != build]
    if fm.get("status") != model.WAITING and not others:
        return ""
    why = ("%s is waiting for version %s" % (build, version) if not others else
           "version %s is shared with %s" % (version, ", ".join(others)))
    return ("%s, so it goes live and is signed off with the whole version: "
            "pipeline signoff --version %s" % (why, version))


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


def _signer(root):
    return layout.current_user(root) or "unknown"


def _branch(root):
    found = subprocess.run(["git", "-C", root, "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True)
    return found.stdout.strip()


def _remote(root, branch):
    """The remote this branch tracks, else the only remote, else origin."""
    if branch:
        found = subprocess.run(["git", "-C", root, "config", "branch.%s.remote" % branch],
                               capture_output=True, text=True)
        if found.stdout.strip():
            return found.stdout.strip()
    remotes = subprocess.run(["git", "-C", root, "remote"], capture_output=True,
                             text=True).stdout.split()
    return remotes[0] if len(remotes) == 1 else "origin"


def _dirty(root):
    out = subprocess.run(["git", "-C", root, "status", "--porcelain"],
                         capture_output=True, text=True, check=True)
    return out.stdout.strip()


def _head(root):
    out = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                         capture_output=True, text=True, check=True)
    return out.stdout.strip()


def _tag_exists(root, tag):
    out = subprocess.run(["git", "-C", root, "tag", "--list", tag],
                         capture_output=True, text=True, check=True)
    return bool(out.stdout.strip())
