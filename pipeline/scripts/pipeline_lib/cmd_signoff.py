"""signoff [build] [--phase <name>] -- the developer's act, recorded.

Refuses on any check failure, which is what makes "the documents match what was built"
structural instead of aspirational.
"""

import subprocess

from . import cmd_check, cmd_index, cmd_new, layout, model, state


def run(args, out):
    root = layout.repo_root()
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

    problems = cmd_check.validate(root, build)
    if problems:
        out.fail("cannot sign off: %d problem%s" % (len(problems), "" if len(problems) == 1 else "s"))
        for code, message in problems:
            out.fail("  %s  %s" % (code, message))
        return 1

    signed = fm.get("signed_off", [])
    would_complete = all(p in set(signed) | {phase} for p in model.PHASES)
    # Development is signed off against a commit, so there must be one: a dirty tree would sign
    # off code nobody can check out again.
    accepting = phase == model.ACCEPT_PHASE and phase not in signed
    needs_commit = phase in model.CLEAN_TREE_PHASES and phase not in signed
    if would_complete or needs_commit:
        dirty = _dirty(root)
        if dirty:
            out.fail("this would %s, but the working tree is not clean:"
                     % ("complete the build" if would_complete else "sign off %s" % phase))
            for line in dirty.split("\n")[:10]:
                out.fail("  %s" % line)
            out.fail("nothing was recorded. Commit, then run signoff again")
            return 1

    if accepting:
        fm["accepted"] = _head(root)
        out.say("accepted: %s (the commit signed off)" % fm["accepted"][:12])

    if phase in signed:
        out.say("%s was already signed off" % phase)
    else:
        signed.append(phase)
        fm["signed_off"] = sorted(set(signed), key=model.phase_index)
        # who, from git rather than prose: documents name roles, but a team needs to know which
        # developer approved
        fm["signed_off_by"] = fm.get("signed_off_by", []) + ["%s=%s" % (phase, _signer(root))]
        out.say("signed off %s" % phase)
    fm["status"] = "signed-off"

    if would_complete:
        tags = ["build/%s" % build]
        if not _tag_exists(root, tags[0]):
            subprocess.run(["git", "-C", root, "tag", tags[0]], check=True)
            out.say("tagged %s" % tags[0])
        version = (fm.get("version") or "").strip()
        if version and version != model.NO_VERSION:
            vtag = "v%s" % version
            tags.append(vtag)
            if not _tag_exists(root, vtag):
                subprocess.run(["git", "-C", root, "tag", vtag], check=True)
                out.say("tagged %s (%s)" % (vtag, fm.get("stage", "")))
        # git push sends no tags, and a pushed tag is not a GitHub Release; both have surprised
        # a developer looking for the version on the forge
        out.say("push the tags: git push origin %s" % " ".join(tags))
        out.say("tags are not releases: making a GitHub Release from a tag is the developer's act")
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


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


def _signer(root):
    found = subprocess.run(["git", "-C", root, "config", "user.name"],
                           capture_output=True, text=True)
    return found.stdout.strip().replace(",", " ") or "unknown"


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
