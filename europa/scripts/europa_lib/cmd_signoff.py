"""signoff [build] [--phase <name>] -- the developer's act, recorded.

Refuses on any check failure, which is what makes "the documents match what was built"
structural instead of aspirational.
"""

import subprocess

from . import cmd_check, cmd_index, cmd_new, cmd_suggest, layout, model, nested, state


def run(args, out):
    root = layout.repo_root()
    named_phase = _flag(args, "--phase")
    # the flag's value is a phase, not the build
    positional = args[:args.index("--phase")] + args[args.index("--phase") + 2:] \
        if "--phase" in args else args
    wanted = [a for a in positional if not a.startswith("-")]

    build = wanted[0] if wanted else layout.current_build(root)
    if layout.is_nested(root, build):
        return _run_nested(root, build, named_phase and model.canonical(named_phase), out)
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    phase = model.canonical(named_phase or fm.get("phase"))
    # an old flat build, or a lite build: every phase at the build's own level
    order = model.phases(fm)

    if phase not in order:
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
    would_complete = all(p in set(signed) | {phase} for p in order)
    # Code is signed off against a commit, so there must be one: a dirty tree would sign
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
            out.fail("nothing was recorded. The developer commits, then run signoff again:")
            out.fail("")
            cmd_suggest.run(["--build", build], out)
            return 1

    signer = _signer(root)
    owner = fm.get("owner", "")
    if owner and signer != owner:
        # the developer who owns a build signs every gate of it; say so rather than refuse, since
        # one person can have two git names
        out.say("note: %s is owned by %s but this sign-off is recorded as %s"
                % (build, owner, signer))

    if accepting:
        fm["accepted"] = _head(root)
        out.say("accepted: %s (the commit signed off)" % fm["accepted"][:12])

    if phase in signed:
        out.say("%s was already signed off" % phase)
    else:
        signed.append(phase)
        fm["signed_off"] = sorted(set(signed), key=lambda p: model.phase_index(p, fm))
        # who, from git rather than prose: documents name roles, but a team needs to know which
        # developer approved. A phase reopened and signed again keeps only its latest signer.
        others = [e for e in fm.get("signed_off_by", []) if not e.startswith(phase + "=")]
        fm["signed_off_by"] = others + ["%s=%s" % (phase, signer)]
        out.say("signed off %s" % phase)
        if model.is_lite(fm):
            _risks_accepted(root, build, phase, out)
    fm["status"] = "signed-off"

    if would_complete:
        main = cmd_check.brief_facts(root).get("main", "").strip()
        here = _branch(root)
        if main and not cmd_check._blank(main) and here != main:
            # tags belong on the commit that went live, which is on main once the build is merged
            out.say("note: the brief's main branch is %s but this is %s; the tags land here"
                    % (main, here or "a detached HEAD"))
        tags = ["build/%s" % build]
        if not _tag_exists(root, tags[0]):
            subprocess.run(["git", "-C", root, "tag", tags[0]], check=True)
            out.say("tagged %s" % tags[0])
        # git push sends no tags, and a pushed tag is not a GitHub Release; both have surprised
        # a developer looking for the build on the forge
        out.say("push the tags: git push %s %s" % (_remote(root, here), " ".join(tags)))
        out.say("tags are not releases: making a GitHub Release from a tag is the developer's act")
        fm["next"] = "build complete"
    else:
        remaining = [p for p in order if p not in fm["signed_off"]]
        fm["next"] = "advance to %s" % remaining[0]
        out.say("next: europa phase %s%s" % (remaining[0], layout.build_arg(root, build)))
        # A phase boundary is a session boundary: the state file carries everything across, and a
        # fresh session is the only durable way onto the next phase's model.
        out.say("end this session; start %s in a fresh session: claude --model %s"
                % (remaining[0], model.PHASE_MODELS[remaining[0]]))

    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))  # status changed, so navigation is now stale
    return 0


def _run_nested(root, build, named_phase, out):
    """signoff for a build made of iterations: the phase in progress, at whichever level it is --
    the iteration's while the build is iterating, the build's own otherwise."""
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    if fm.get("status") == "abandoned":
        out.fail("%s is abandoned; there is nothing left to sign off" % build)
        return 1
    if fm.get("status") == "blocked":
        out.fail("build is blocked on %s; resolve it before signing off"
                 % (", ".join(fm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    spath, sfm, sbody, phase, name = nested.working(root, build, fm)
    if phase == "iterating":
        out.fail("no iteration is in progress, so there is nothing to sign off. Start the next "
                 "one (europa iteration new <slug>), or move to publish (europa phase 5-publish)")
        return 1
    if named_phase and named_phase != phase:
        out.fail("%s is not the phase in progress; %s is%s"
                 % (named_phase, phase, " (iteration %s)" % name if name else ""))
        return 1
    if name and sfm.get("status") == "blocked":
        out.fail("iteration %s is blocked on %s; resolve it before signing off"
                 % (name, ", ".join(sfm.get("blocked_on", [])) or "an unrecorded question"))
        return 1

    problems = cmd_check.validate(root, build)
    if problems:
        out.fail("cannot sign off: %d problem%s" % (len(problems), "" if len(problems) == 1 else "s"))
        for code, message in problems:
            out.fail("  %s  %s" % (code, message))
        return 1

    signed = sfm.get("signed_off", [])
    completing = phase == "5-publish" and phase not in signed
    accepting = phase == model.ACCEPT_PHASE and phase not in signed
    if completing or (phase in model.CLEAN_TREE_PHASES and phase not in signed):
        dirty = _dirty(root)
        if dirty:
            out.fail("this would %s, but the working tree is not clean:"
                     % ("complete the build" if completing else "sign off %s" % phase))
            for line in dirty.split("\n")[:10]:
                out.fail("  %s" % line)
            out.fail("nothing was recorded. The developer commits, then run signoff again:")
            out.fail("")
            cmd_suggest.run(["--build", build], out)
            return 1

    signer = _signer(root)
    owner = fm.get("owner", "")
    if owner and signer != owner:
        out.say("note: %s is owned by %s but this sign-off is recorded as %s"
                % (build, owner, signer))

    where = "%s in %s" % (phase, name) if name else phase
    if accepting:
        sfm["accepted"] = _head(root)
        out.say("accepted: %s (the commit signed off)" % sfm["accepted"][:12])
    if phase in signed:
        out.say("%s was already signed off" % where)
    else:
        sfm["signed_off"] = signed + [phase]
        others = [e for e in sfm.get("signed_off_by", []) if not e.startswith(phase + "=")]
        sfm["signed_off_by"] = others + ["%s=%s" % (phase, signer)]
        out.say("signed off %s" % where)
    sfm["status"] = "signed-off"

    if name:
        following = _following(phase)
        if following:
            sfm["next"] = "advance to %s" % following
            out.say("next: europa phase %s%s" % (following, layout.build_arg(root, build)))
            _session(out, following)
        else:
            # review signed off: the iteration is done, and the build is free for the next one
            sfm["next"] = "iteration complete"
            fm["iteration"] = ""
            fm["status"] = "in-progress"
            fm["next"] = "start the next iteration (europa iteration new <slug>), or move to " \
                         "publish (europa phase 5-publish) once every requirement is met"
            out.say("iteration %s complete" % name)
            arg = layout.build_arg(root, build)
            out.say("next: europa iteration new <slug>%s, or europa phase 5-publish%s"
                    % (arg, arg))
        state.touch(sfm)
        state.write(spath, sfm, sbody)
        state.touch(fm)
        state.write(path, fm, body)
    else:
        if phase == "1-scope":
            sfm["next"] = "start the first iteration: europa iteration new <slug>"
            out.say("next: europa iteration new <slug>%s" % layout.build_arg(root, build))
            _session(out, "2-design")
        else:
            _branch_note(root, out)
            tags = [_tag(root, build, out)]
            tags += _close_adopted(root, build, fm, signer, out)
            _push_hint(root, tags, out)
            sfm["next"] = "build complete"
        state.touch(sfm)
        state.write(spath, sfm, sbody)
    cmd_index.run([], cmd_new._quiet(out))
    return 0


def _risks_accepted(root, build, phase, out):
    """L9: an agent check left unchecked is a risk the developer accepts at the gate of the phase
    that records it. Name each one, so the sign-off is the acceptance and not a surprise later."""
    path = layout.phase_path(root, build, phase)
    try:
        rows = cmd_check.risk_accepted(cmd_check._read(path))
    except OSError:
        return
    if rows:
        out.say("risk accepted, not checked: %s" % ", ".join(rows))


def _following(phase):
    order = model.ITERATION_PHASES
    i = order.index(phase)
    return order[i + 1] if i + 1 < len(order) else None


def _session(out, phase):
    # a phase boundary is a session boundary, as in a flat build
    out.say("end this session; start %s in a fresh session: claude --model %s"
            % (phase, model.PHASE_MODELS[phase]))


def _branch_note(root, out):
    main = cmd_check.brief_facts(root).get("main", "").strip()
    here = _branch(root)
    if main and not cmd_check._blank(main) and here != main:
        out.say("note: the brief's main branch is %s but this is %s; the tags land here"
                % (main, here or "a detached HEAD"))


def _tag(root, build, out):
    """The build is live: tag it where it went live from. Returns the tag."""
    tag = "build/%s" % build
    if not _tag_exists(root, tag):
        subprocess.run(["git", "-C", root, "tag", tag], check=True)
        out.say("tagged %s" % tag)
    return tag


def _push_hint(root, tags, out):
    # git push sends no tags
    out.say("push the tag%s: git push %s %s" % ("" if len(tags) == 1 else "s",
                                                _remote(root, _branch(root)), " ".join(tags)))


def _close_adopted(root, build, fm, signer, out):
    """Each adopted build went live just now, with this one (D13): sign off its publish, point it
    here, and tag it. The one change ever made to an old build's files -- new progress, not a
    rewrite. Returns the tags made."""
    tags = []
    for old in fm.get("adopted", []):
        path = layout.state_path(root, old)
        ofm, obody = state.read(path)
        if model.finished(ofm):
            out.say("%s was already complete; left as it is" % old)
            continue
        if "5-publish" not in ofm.get("signed_off", []):
            ofm["signed_off"] = ofm.get("signed_off", []) + ["5-publish"]
        others = [e for e in ofm.get("signed_off_by", []) if not e.startswith("5-publish=")]
        ofm["signed_off_by"] = others + ["5-publish=%s" % signer]
        ofm["phase"] = "5-publish"
        ofm["status"] = "signed-off"
        ofm["gate"] = model.GATES["5-publish"]
        ofm["published_by"] = build
        ofm["next"] = "build complete: went live with %s" % build
        state.touch(ofm)
        state.write(path, ofm, obody)
        tags.append(_tag(root, old, out))
        out.say("closed %s: it went live with this build" % old)
    return tags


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
