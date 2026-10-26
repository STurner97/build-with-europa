"""evidence <command...> -- run it and quote it, verbatim, into the current document.

This mechanises "any claim about a system you do not control must quote the command and output
that prove it". Without it the rule depends on an agent choosing to paste accurately from memory,
which is the failure the rule exists to prevent.

The current document is the build's phase document, or a small version's version.md.
"""

import os
import shutil
import subprocess

from . import layout, state

HEADING = "## Evidence"
MAX_LINES = 60


def run(args, out):
    if not args:
        out.usage("evidence <command...>")
        return 2

    root = layout.repo_root()
    target = _target(root)
    if not os.path.exists(target):
        out.fail("no document to quote into yet: %s" % layout.rel(root, target))
        return 1

    command = " ".join(args)
    # bash, not /bin/sh: a bash-only construct under sh fails partway through a compound command
    # and can leave its side effects behind, with a broken evidence block to show for it
    result = subprocess.run(command, shell=True, capture_output=True, text=True, cwd=root,
                            executable=shutil.which("bash"))
    output = (result.stdout + result.stderr).rstrip("\n")
    lines = output.split("\n")
    if len(lines) > MAX_LINES:
        lines = lines[:MAX_LINES] + ["... %d more lines" % (len(output.split("\n")) - MAX_LINES)]

    block = ["```console", "$ %s" % command] + lines
    if result.returncode != 0:
        # a command that failed is evidence too; an agent quietly retrying until something
        # passes is the behaviour this guards against
        block.append("[exit %d]" % result.returncode)
    block.append("```")

    _append(target, "\n".join(block))
    out.say("updated %s: appended a %d-line evidence block (exit %d)"
            % (layout.rel(root, target), len(lines), result.returncode))
    if result.returncode != 0:
        out.say("the command failed; the failure is recorded rather than hidden")
    return 0


def _target(root):
    version = layout.current_version(root)
    vfm, _ = state.read(layout.version_path(root, version))
    if vfm.get("type") == "small" or not layout.in_progress(vfm) or vfm.get("step") == "publish":
        return layout.version_path(root, version)
    build = layout.current_build(root)
    fm, _ = state.read(layout.state_path(root, build))
    return layout.phase_path(root, build, fm["phase"])


def _append(path, block):
    with open(path, encoding="utf-8") as fh:
        text = fh.read().rstrip("\n")
    if HEADING not in text:
        text += "\n\n" + HEADING
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n\n" + block + "\n")
