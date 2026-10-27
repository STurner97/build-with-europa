"""id [--parse <build>] -- the id the next build would get, or the parts of an existing one.

Ids are generated, never composed by hand: `pipeline new` allocates one, and this previews it.
"""

from . import build_id, layout


def run(args, out):
    root = layout.repo_root()
    if "--parse" in args:
        i = args.index("--parse")
        if i + 1 >= len(args):
            out.usage("id [--parse <build>]")
            return 2
        name = args[i + 1].rstrip("/").split("/")[-1]
        found = build_id.parts(name)
        if found is None:
            out.fail("%r is not a build name" % name)
            return 1
        for key in ("initials", "date", "branch", "number", "slug"):
            if key in found:
                out.say("%-9s %s" % (key, found[key]))
        if "initials" not in found:
            out.say("(a sequential id from before composite ids; it is never renamed)")
        return 0

    try:
        who, who_from = build_id.initials(root)
        where, raw = build_id.branch(root)
        new = build_id.next_id(root, layout.builds(root))
    except build_id.IdError as exc:
        out.fail(str(exc))
        return 1
    out.say(new)
    out.say("  initials  %s  (from %s; override: git config pipeline.initials)" % (who, who_from))
    out.say("  date      %s  (today)" % build_id.date_part())
    out.say("  branch    %s%s" % (where, "" if where == raw else "  (from %s)" % raw))
    out.say("  number    %s  (next for this initials, date and branch)" % new.rsplit(".", 1)[1])
    out.say("nothing created; pipeline new <slug> allocates it")
    return 0
