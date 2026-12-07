"""next "<text>" -- set the immediate next action, the most valuable line in the state file.

Exists because `phase` writes a placeholder and every later edit otherwise has to guess the
current value to patch it.
"""

from . import cmd_index, cmd_new, layout, nested, state


def run(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    if not wanted:
        out.usage('next "<the immediate next action>" [build]')
        return 2

    root = layout.repo_root()
    text = wanted[0].strip()
    build = wanted[1] if len(wanted) > 1 else layout.current_build(root)
    if not text:
        out.fail("next cannot be empty; it is what tells whoever returns where to start")
        return 1

    path = layout.state_path(root, build)
    fm, body = state.read(path)
    if layout.is_nested(root, build):
        # while an iteration is in progress, its next action is the one that matters
        path, fm, body, _, _ = nested.working(root, build, fm)
    if fm.get("next") == text:
        out.say("next already reads that")
        return 0

    out.say("next: %s" % text)
    fm["next"] = text
    state.touch(fm)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))
    return 0
