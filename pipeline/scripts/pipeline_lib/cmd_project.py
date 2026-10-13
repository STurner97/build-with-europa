"""project [fact] -- read a fact from the project's own documentation.

The skills own the process; the project's documentation owns the facts. This is the seam.
"""

import os

from . import cmd_check, layout


def run(args, out):
    root = layout.repo_root()
    path = layout.brief_path(root)
    if not os.path.exists(path):
        out.fail("no project brief at docs/project.md")
        out.say("write one with the pipeline-docs skill: it reads the project's existing "
                "documentation and links to it rather than duplicating it")
        return 1

    with open(path, encoding="utf-8") as fh:
        facts = cmd_check._facts(fh.read())

    wanted = [a for a in args if not a.startswith("-")]
    if not wanted:
        for key in sorted(facts):
            out.say("%-8s %s" % (key, facts[key]))
        return 0

    key = wanted[0]
    if key not in facts:
        out.fail("the brief records no %r (has: %s)" % (key, ", ".join(sorted(facts))))
        return 1
    if cmd_check._blank(facts[key]):
        out.fail("the brief records %s as none" % key)
        return 1
    out.say(facts[key])
    return 0
