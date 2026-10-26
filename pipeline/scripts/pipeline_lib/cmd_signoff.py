"""signoff [build | version] -- the developer's act, recorded.

One command for every gate: a build's four phases, a version's approval for go-live (publish, or
a small version's single sign-off), and a version going live. Refuses on any check failure, which
is what makes "the documents match what was built" structural instead of aspirational.

The approval pins the commit that goes live. The live sign-off tags the commit on the main branch
where that approval arrived -- never HEAD, which by then may carry the next version's work.
"""

import subprocess

from . import (cmd_check, cmd_index, cmd_suggest, cmd_version, gates, gitread, layout, model,
               state, versions)


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    target = wanted[0] if wanted else _default(root)
    if "/" in target:
        return _build(root, target, out)
    return _version(root, target, out)


def _default(root):
    """Whatever is awaiting the developer's sign-off: the version if it is, else its build."""
    version = layout.current_version(root)
    fm, _ = state.read(layout.version_path(root, version))
    if fm.get("status") == "awaiting-signoff" or fm.get("type") == "small" \
            or not layout.in_progress(fm) or fm.get("step") == "publish":
        return version
    return layout.current_build(root)


# ======================================================================== a build

def _build(root, build, out):
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    phase = fm.get("phase")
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
        _refuse(out, "cannot sign off", problems)
        return 1

    signed = fm.get("signed_off", [])
    # Review is signed off against a commit, so there must be one: a dirty tree would sign off
    # code nobody can check out again.
    if phase in model.CLEAN_TREE_PHASES and phase not in signed and _refuse_dirty(
            root, "sign off %s" % phase, ["--build", build], out):
        return 1

    signer = _signer(root)
    _note_owner(build, fm, signer, out)
    commit = ""
    if phase == model.ACCEPT_PHASE and phase not in signed:
        commit = fm["accepted"] = _head(root)
        out.say("accepted: %s (the reviewed commit)" % commit[:12])

    if phase in signed:
        out.say("%s was already signed off" % phase)
    else:
        _record(fm, phase, signer, model.phase_index)
    fm["status"] = "signed-off"
    version = layout.split(build)[0]
    remaining = [p for p in model.PHASES if p not in fm["signed_off"]]
    if remaining:
        fm["next"] = "advance to %s" % remaining[0]
        then = [gates.next_line(remaining[0])]
    else:
        fm["next"] = "build complete; another build in %s, or publish it" % version
        then = ["Build complete. Next, the developer decides:",
                "  another build in %s: %s on Opus, in a fresh session" % (
                    version, model.SKILLS["1-requirements"]),
                "  or publish the version: %s on Sonnet, in a fresh session" % (
                    model.SKILLS["publish"])]
    state.touch(fm)
    state.write(path, fm, body)
    out.say("updated %s" % layout.rel(root, path))
    for changed in cmd_index.refresh(root, version):
        out.say("updated %s" % changed)
    gates.passed(out, build, phase, signer, commit, then)
    out.say("commit the state file the sign-off rewrote: pipeline suggest")
    return 0


# ======================================================================== a version

def _version(root, version, out):
    path = layout.version_path(root, version)
    fm, body = state.read(path)
    if fm.get("status") == "abandoned":
        out.fail("version %s is abandoned; there is nothing left to sign off" % version)
        return 1
    gate = cmd_check.gate_of(fm)
    if not gate:
        out.fail("version %s is still building: its builds are signed off one by one. When every "
                 "build is reviewed: pipeline phase publish" % version)
        return 1
    if gate == "live" and "live" in fm.get("signed_off", []):
        out.say("version %s is already live" % version)
        return 0
    if gate == "live":
        return _live(root, version, fm, body, out)
    return _approve(root, version, fm, body, gate, out)


def _approve(root, version, fm, body, gate, out):
    """The version approved for go-live, at the commit that goes live."""
    # committed first: the precheck reads the commit, so uncommitted work would be misjudged
    if _refuse_dirty(root, "approve version %s" % version, [], out):
        return 1
    problems = cmd_check.validate_version(root, version)
    if problems:
        _refuse(out, "cannot approve version %s" % version, problems)
        return 1
    signer = _signer(root)
    _note_owner(version, fm, signer, out)
    commit = fm["approved"] = _head(root)
    _record(fm, "publish", signer, ["publish", "live"].index)
    fm["step"] = "live"
    fm["status"] = "in-progress"
    fm["gate"] = model.GATES["live"]
    fm["next"] = ("the developer commits this approval, merges it into %s, and goes live "
                  "following the go-live checklist" % (cmd_check.main_branch(root) or "main"))
    state.touch(fm)
    state.write(path_of(root, version), fm, body)
    out.say("updated %s" % layout.rel(root, path_of(root, version)))
    gates.passed(out, version, gate, signer, commit, [
        "Approved for go-live at %s. Then, by hand:" % commit[:12],
        "  1. commit the approval (pipeline suggest)",
        "  2. merge that commit into %s: pipeline version show prints the command"
        % (cmd_check.main_branch(root) or "the main branch"),
        "  3. go live, following the version's go-live checklist",
        gates.next_line("live"),
    ])
    return 0


def _live(root, version, fm, body, out):
    """The version live: every check has a result, and it is tagged where it went live."""
    problems = cmd_check.validate_version(root, version) + cmd_check.live_problems(
        root, version, fm)
    problems = list(dict.fromkeys(problems))
    if problems:
        _refuse(out, "cannot sign off version %s as live" % version, problems)
        return 1
    main = cmd_check.main_branch(root)
    went_live = gitread.went_live_at(root, cmd_version.merge_target(root, version, fm), main)
    tag = "v%s" % version
    if not gitread.resolve(root, "refs/tags/%s" % tag):
        subprocess.run(["git", "-C", root, "tag", tag, went_live], check=True)
        out.say("tagged %s at %s, where it went live on %s" % (tag, went_live[:12], main))
    signer = _signer(root)
    _note_owner(version, fm, signer, out)
    fm["live"] = went_live
    _record(fm, "live", signer, ["publish", "live"].index)
    fm["next"] = "version live; start the next one on this branch when there is one"
    state.touch(fm)
    state.write(path_of(root, version), fm, body)
    out.say("updated %s" % layout.rel(root, path_of(root, version)))
    gates.passed(out, version, "live", signer, went_live, [
        "Tagged %s. Push it: git push %s %s" % (tag, _remote(root), tag),
        "Commit the live record on the branch; it reaches %s with the next merge" % main,
        "Next: the next version on this branch, when there is one: pipeline version new <name>",
    ])
    return 0


def path_of(root, version):
    return layout.version_path(root, version)


# ======================================================================== shared

def _record(fm, step, signer, order):
    signed = fm.get("signed_off", [])
    fm["signed_off"] = sorted(set(signed) | {step}, key=order)
    # who, from git rather than prose: documents name roles, but a team needs to know which
    # developer approved. A step reopened and signed again keeps only its latest signer.
    others = [e for e in fm.get("signed_off_by", []) if not e.startswith(step + "=")]
    fm["signed_off_by"] = others + ["%s=%s" % (step, signer)]
    fm["status"] = "signed-off"


def _refuse(out, what, problems):
    out.fail("%s: %d problem%s" % (what, len(problems), "" if len(problems) == 1 else "s"))
    for code, message in problems:
        out.fail("  %s  %s" % (code, message))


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


def _note_owner(target, fm, signer, out):
    owner = fm.get("owner", "")
    if owner and signer != owner:
        # the developer who owns the work signs its gates; say so rather than refuse, since one
        # person can have two git names
        out.say("note: %s is owned by %s but this sign-off is recorded as %s"
                % (target, owner, signer))


def _signer(root):
    return layout.current_user(root) or "unknown"


def _remote(root):
    """The remote this branch tracks, else the only remote, else origin."""
    branch = layout.current_branch(root)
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
