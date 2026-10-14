#!/usr/bin/env python3
"""The sign-off gate as a Stop hook: a turn cannot end with a gate crossed or bookkeeping adrift.

Three constraints, because an always-on blocking hook that gets them wrong is a hook that gets
uninstalled:

1. Silent no-op outside pipeline projects. No builds in the repo means exit 0, immediately.
2. Blocks on bookkeeping and gates only, never on judgement -- and a phase still in progress is
   not yet expected to be complete, so content checks apply only once it claims to be done.
3. PIPELINE_GATE=off releases it without editing settings.

Any unexpected failure also exits 0. A bug in here must never trap a session.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "scripts"))


def main():
    if os.environ.get("PIPELINE_GATE", "").lower() in ("off", "0", "false"):
        return 0

    payload = {}
    try:
        raw = sys.stdin.read()
        if raw.strip():
            payload = json.loads(raw)
    except (ValueError, OSError):
        payload = {}

    if payload.get("stop_hook_active"):  # already stopped once; never loop
        return 0

    start = payload.get("cwd") or os.getcwd()

    from pipeline_lib import cmd_check, layout, model, state

    try:
        root = layout.repo_root(start)
    except layout.LayoutError:
        return 0
    if not layout.has_builds(root):
        return 0

    blocking = []
    for build in layout.builds(root):
        try:
            fm, _ = state.read(layout.state_path(root, build))
        except (OSError, state.StateError):
            continue
        # an abandoned build is still checked, but validate holds it to bookkeeping only
        if fm.get("status") == "signed-off" and _complete(fm, model):
            continue
        problems = cmd_check.validate(root, build)
        if fm.get("status") in ("in-progress", "blocked"):
            # mid-phase: an unfinished document is not a gate crossed
            problems = cmd_check.bookkeeping_only(problems)
        for code, message in problems:
            blocking.append("%s  %s  %s" % (build, code, message))

    if not blocking:
        return 0

    print("Pipeline gate: the bookkeeping does not match the work.", file=sys.stderr)
    for line in blocking[:12]:
        print("  %s" % line, file=sys.stderr)
    if len(blocking) > 12:
        print("  ... %d more; run: pipeline check" % (len(blocking) - 12), file=sys.stderr)
    print("", file=sys.stderr)
    print("Fix these, or set PIPELINE_GATE=off for this session.", file=sys.stderr)
    return 2


def _complete(fm, model):
    return all(p in fm.get("signed_off", []) for p in model.PHASES)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # a bug in the gate must never trap a session
        sys.exit(0)
