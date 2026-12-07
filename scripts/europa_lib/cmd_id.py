"""id [--parse <build>] -- the id the next build would get, or the parts of an existing one.

Names are generated, never composed by hand: `europa new` makes one, and this previews it.
"""

import datetime

from . import argv, build_id, layout


def run(args, out):
    root = layout.repo_root()
    if "--parse" in args:
        given = argv.value(args, "--parse")
        if given is None:
            out.usage("id [--parse <build>]")
            return 2
        name = given.rstrip("/").split("/")[-1]
        found = build_id.parts(name)
        if found is None:
            out.fail("%r is not a build name" % name)
            return 1
        for key in ("initials", "date", "branch", "number", "slug"):
            if key in found:
                out.say("%-9s %s" % (key, found[key]))
        if "number" in found and "initials" not in found:
            out.say("(a sequential id from before composite ids; it is never renamed)")
        elif "initials" in found:
            out.say("(an old flat build's id; it is never renamed)")
        return 0

    try:
        where, raw = build_id.branch(root)
    except build_id.IdError as exc:
        out.fail(str(exc))
        return 1
    out.say(build_id.nested_name(root, "<slug>"))
    out.say("  date      %s  (today)" % datetime.date.today().isoformat())
    out.say("  branch    %s%s" % (where, "" if where == raw else "  (from %s)" % raw))
    out.say("  slug      the build's short name, given to europa new <slug>")
    out.say("nothing created; europa new <slug> creates it, and refuses a name that exists")
    return 0
