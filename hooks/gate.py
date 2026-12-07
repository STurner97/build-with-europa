#!/usr/bin/env python3
"""The sign-off gate as a Stop hook: a turn cannot end with a gate crossed or bookkeeping adrift.

Three constraints, because an always-on blocking hook that gets them wrong is a hook that gets
uninstalled:

1. Silent no-op outside europa projects. No builds in the repo means exit 0, immediately.
2. Blocks on bookkeeping and gates only, never on judgement -- and a phase still in progress is
   not yet expected to be complete, so content checks apply only once it claims to be done.
3. It is intended behaviour: a blocked turn is released by fixing what it reports, never by switching it off.

On a team it enforces only the builds this developer owns, and never a tool missing from this
machine: a teammate's build is theirs to finish.

Any unexpected failure also exits 0. A bug in here must never trap a session.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "scripts"))


def main():
    if os.environ.get("EUROPA_GATE", "").lower() in ("off", "0", "false"):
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

    from europa_lib import cmd_check, layout

    try:
        root = layout.repo_root(start)
    except layout.LayoutError:
        return 0
    if not layout.has_builds(root):
        return 0

    me = layout.current_user(root)
    blocking = ["%s  %s  %s" % problem for problem in cmd_check.gate(root, me)]

    if not blocking:
        return 0

    print("Europa gate: the bookkeeping does not match the work.", file=sys.stderr)
    for line in blocking[:12]:
        print("  %s" % line, file=sys.stderr)
    if len(blocking) > 12:
        print("  ... %d more; run: europa check" % (len(blocking) - 12), file=sys.stderr)
    print("", file=sys.stderr)
    print("Fix these before the turn can end.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # a bug in the gate must never trap a session
        sys.exit(0)
