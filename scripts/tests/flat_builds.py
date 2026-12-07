"""Old flat builds, made as `europa new` made them before builds had iterations, with the
composite ids (<INITIALS><YYMMDD>.<BRANCH>.<NN>.<slug>) they were named by. The dispatcher no
longer makes them, but still reads, checks and finishes them, so the tests need them.
"""

import datetime
import os
import re
import subprocess
import unicodedata

from europa_lib import argv, build_id, cmd_index, cmd_new, docs, layout, model, state

IdError = build_id.IdError


def create_flat(args, out):
    """new, as it was for an old flat build. Not reachable from the command line."""
    if not args or args[0].startswith("-"):
        out.usage("new <slug> [--small] [--title \"Human title\"]")
        return 2

    slug = args[0]
    rest = args[1:]
    small = "--small" in rest
    title = argv.value(rest, "--title") or slug.replace("-", " ").capitalize()

    if not build_id.SLUG_RE.match(slug):
        out.fail("slug must be lowercase words joined by hyphens: %r" % slug)
        return 1

    root = layout.repo_root()
    # The id alone is unique, so two developers may both pick a slug like login-page.
    try:
        ident = next_id(root, layout.builds(root))
    except build_id.IdError as exc:
        out.fail(str(exc))
        return 1
    build = "%s.%s" % (ident, slug)
    folder = layout.build_dir(root, build)
    os.makedirs(folder, exist_ok=True)

    path = layout.state_path(root, build)
    if os.path.exists(path):
        out.say("already there: %s" % cmd_new._rel(root, path))
        return 0

    text = docs.template("0-build.md", {
        "BUILD": build,
        "ID": ident,
        "TITLE": title,
        "SIZE": "small" if small else "standard",
        "FORMAT": str(model.FORMAT),
        "GATE": model.GATES["1-requirements"],
        "NEXT": "scope the build with the developer",
        "DATE": state.today(),
    })
    cmd_new._write_with_owner(root, path, text)

    out.say("created %s (size: %s)" % (cmd_new._rel(root, path), "small" if small else "standard"))
    if cmd_new._scaffold_brief(root):
        out.say("created %s -- the project's facts go here, and europa reads them from here"
                % cmd_new._rel(root, layout.brief_path(root)))
    cmd_index.run([], cmd_new._quiet(out))
    if not small:
        out.say("next: europa phase 1-requirements%s" % layout.build_arg(root, build))
    out.say("gate: %s" % model.GATES["1-requirements"])
    return 0


def initials(root):
    """(initials, where they came from). europa.initials wins, for two people who share them.

    pipeline.initials is the same setting from before the rename, still honoured.
    """
    for key in ("europa.initials", "pipeline.initials"):
        letters = _ascii_letters(_git_config(root, key) or "")
        if letters:
            return letters, "git config %s" % key
    name = _git_config(root, "user.name")
    letters = "".join(_ascii_letters(word)[:1] for word in name.split())
    if not letters:
        raise IdError("no initials to name the build by: set git config user.name, or "
                      "git config europa.initials")
    return letters, "user.name %r" % name


def date_part(today=None):
    return (today or datetime.date.today()).strftime("%y%m%d")


def next_id(root, existing, today=None):
    """The id the next build gets: the next number under this person's prefix for today."""
    who, _ = initials(root)
    where, _ = build_id.branch(root)
    prefix = "%s%s.%s." % (who, date_part(today), where)
    taken = []
    for name in existing:
        match = build_id._composite(name)
        if match and name.startswith(prefix):
            taken.append(int(match.group(4)))
    return "%s%02d" % (prefix, max(taken) + 1 if taken else 1)


def _ascii_letters(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z]", "", plain).upper()


def _git_config(root, key):
    found = subprocess.run(["git", "-C", root, "config", key], capture_output=True, text=True)
    return found.stdout.strip()
