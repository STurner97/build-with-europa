"""suggest [--build <build or version>] [--all] -- the files to commit and a message in the repo's own style.

Pipeline never makes a commit. This command only reads git (see gitread) and prints what the
developer could run: one suggested commit per concern, each with its files and a message that
follows the project's convention. The words for what changed are left as <what changed> for the
agent to write, because no script knows them.
"""

import collections
import fnmatch
import os
import re
import shlex

from . import cmd_check, gitread, layout

SAMPLE = 30  # how many recent subjects to learn the message style from
PLACEHOLDER = "<what changed>"
# Run-time output that is probably not meant for the repository: listed, never suggested.
ARTEFACTS = ("bin", "obj", "node_modules", "__pycache__", ".vs", ".idea", "TestResults",
             "*.log", "*.pyc", "*.user", "*.suo", "*.db", "*.sqlite", "*.tmp", ".DS_Store")
ROOT_GROUP = "(repository root)"


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    flat = "--all" in args
    if "--build" in args:
        index = args.index("--build")
        wanted = [args[index + 1]] if index + 1 < len(args) else []
        if not wanted:
            out.usage("suggest [--build <build or version>] [--all]")
            return 2

    files = pending(root)
    if not files:
        out.say("nothing to commit: the working tree is clean")
        return 0

    subjects = gitread.read(root, "log", "--no-merges", "--format=%s", "-n", str(SAMPLE),
                            tolerate_failure=True).split("\n")
    subjects = [s for s in subjects if s.strip()]
    style = message_style(root, subjects)

    out.say("%d file%s pending. Suggested commits, for the developer to run; pipeline never "
            "commits." % (len(files), "" if len(files) == 1 else "s"))
    out.say("")
    out.say("message style: %s" % style["describe"])
    for subject in subjects[:3]:
        out.say("  e.g. %s" % subject)
    out.say("")

    if flat:
        _emit(out, "1 of 1", "everything pending", style, None, files)
        return 0

    groups, unclear = group(root, files, _version(root, wanted))
    for number, (label, slot, members) in enumerate(groups, 1):
        _emit(out, "%d of %d" % (number, len(groups)), label, style, slot, members)
    if unclear:
        out.say("check before committing (in no suggestion above):")
        for status, path, why in unclear:
            out.say("  %-2s %s    %s" % (status, path, why))
    return 0


def pending(root):
    """[(status, path)] for every changed or untracked file, one per file."""
    raw = gitread.read(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    entries = raw.split("\0")
    found, i = [], 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":  # the next entry is the name it came from
            i += 1
        found.append((code.replace(" ", "")[:1] or "M" if code != "??" else "?", path))
    return found


def message_style(root, subjects):
    """How the next message should read. The brief's `commits` fact wins; otherwise the style the
    recent history already follows; otherwise caveman, for a repository with no history."""
    brief = _brief_pattern(root)
    if brief:
        return {"pattern": brief, "describe": "%s  (from the brief's `commits` fact)" % brief,
                "apps": _apps(subjects, _prefix_of(brief))}
    prefix, followed = _history_prefix(subjects)
    if prefix is not None and followed * 2 >= len(subjects):
        pattern = "%s - <App> - %s" % (prefix, PLACEHOLDER) if prefix else \
            "<App> - %s" % PLACEHOLDER
        return {"pattern": pattern,
                "describe": "%s  (%d of the last %d commits follow it)"
                            % (pattern, followed, len(subjects)),
                "apps": _apps(subjects, prefix)}
    return {"pattern": PLACEHOLDER, "apps": {},
            "describe": "no convention found in %d commit%s: a short plain subject, "
                        "%s" % (len(subjects), "" if len(subjects) == 1 else "s", PLACEHOLDER)}


def _brief_pattern(root):
    path = layout.brief_path(root)
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        value = cmd_check._facts(fh.read()).get("commits", "")
    if cmd_check._blank(value):
        return ""
    ticked = re.search(r"`([^`]+)`", value)
    return (ticked.group(1) if ticked else value).strip()


def _split(subject):
    return [part.strip() for part in subject.split(" - ")]


def _history_prefix(subjects):
    """(first part, how many subjects follow `<first> - <App> - <what>`) for the commonest one."""
    counts = collections.Counter(_split(s)[0] for s in subjects if len(_split(s)) >= 3)
    if not counts:
        return None, 0
    prefix, followed = counts.most_common(1)[0]
    return prefix, followed


def _prefix_of(pattern):
    parts = _split(pattern)
    return parts[0] if len(parts) >= 3 and "<" not in parts[0] else None


def _apps(subjects, prefix):
    """The second part of the subjects that follow the prefix, keyed by a plain lower-case form,
    so a folder named StudentPortal finds the `Student portal` the history sometimes wrote."""
    apps = {}
    for subject in subjects:
        parts = _split(subject)
        if len(parts) >= 3 and (prefix is None or parts[0] == prefix):
            apps.setdefault(_plain(parts[1]), collections.Counter())[parts[1]] += 1
    return {key: counter.most_common(1)[0][0] for key, counter in apps.items()}


def _plain(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _version(root, wanted):
    """The version whose documents belong in this commit: named (as a version or a build in it),
    else the current one."""
    if wanted:
        return layout.split(wanted[0])[0]
    try:
        return layout.current_version(root)
    except layout.LayoutError:
        return None


def group(root, files, version):
    """([(label, app slot, [(status, path)])], [(status, path, reason)]). The version's documents
    are their own group; code is grouped by top-level folder; run-time output and other versions'
    documents are listed for the developer to look at, never suggested."""
    dev = os.path.relpath(layout.dev_root(root), root).replace(os.sep, "/").lower()
    groups = collections.OrderedDict()
    unclear = []
    for status, path in files:
        parts = path.split("/")
        artefact = _artefact(parts)
        if artefact:
            unclear.append((status, path, "looks like run-time output (%s)" % artefact))
            continue
        lowered = path.lower()
        if lowered.startswith(dev + "/"):
            inside = path[len(dev) + 1:].split("/")
            owner = inside[0] if len(inside) > 1 else None
            if owner and version and owner != version:
                unclear.append((status, path, "another version's documents: theirs to commit"))
                continue
            key = ("docs", "version %s" % version if version else "pipeline")
        else:
            key = ("code", parts[0] if len(parts) > 1 else ROOT_GROUP)
        groups.setdefault(key, []).append((status, path))

    ordered = sorted(groups, key=lambda k: (k[0] == "docs", k[1].lower()))
    result = []
    for key in ordered:
        kind, name = key
        if kind == "docs":
            result.append(("documents (%s)" % name, "Docs", groups[key]))
        else:
            result.append((name, None if name == ROOT_GROUP else name, groups[key]))
    return result, unclear


def _artefact(parts):
    for part in parts:
        for pattern in ARTEFACTS:
            if fnmatch.fnmatch(part, pattern):
                return pattern
    return ""


def _emit(out, position, label, style, slot, files):
    out.say("commit %s: %s" % (position, label))
    for status, path in files:
        out.say("  %-2s %s" % (status, path))
    out.say("  git add -- %s" % " ".join(shlex.quote(path) for _, path in files))
    out.say("  git commit -m %s" % shlex.quote(_message(style, slot)))
    out.say("")


def _message(style, slot):
    """The pattern with the app slot filled in; the words for what changed are left to the agent."""
    pattern = style["pattern"]
    if slot:
        known = style["apps"].get(_plain(slot), slot)
        pattern = re.sub(r"<(?:app|area)>", known, pattern, flags=re.I)
    return pattern
