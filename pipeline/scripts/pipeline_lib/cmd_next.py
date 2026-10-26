"""next "<text>" [build | version] -- set the immediate next action, the most valuable line in a
state file.

Exists because `phase` writes a placeholder and every later edit otherwise has to guess the
current value to patch it. With no target it is the current build, or the version once no build
is in progress.
"""

from . import layout, state


def run(args, out):
    wanted = [a for a in args if not a.startswith("-")]
    if not wanted:
        out.usage('next "<the immediate next action>" [build | version]')
        return 2

    root = layout.repo_root()
    text = wanted[0].strip()
    if not text:
        out.fail("next cannot be empty; it is what tells whoever returns where to start")
        return 1
    target = wanted[1] if len(wanted) > 1 else _current(root)
    path = layout.state_path(root, target) if "/" in target else layout.version_path(root, target)
    fm, body = state.read(path)
    if fm.get("next") == text:
        out.say("next already reads that")
        return 0
    fm["next"] = text
    state.touch(fm)
    state.write(path, fm, body)
    out.say("updated %s" % layout.rel(root, path))
    out.say("next: %s" % text)
    return 0


def _current(root):
    try:
        return layout.current_build(root)
    except layout.LayoutError:
        return layout.current_version(root)
