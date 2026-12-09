"""git -- what is waiting to be committed, for the agent to group into commits.

Europa never makes a commit, and this command never groups files or writes a message: which
files belong together is judged from the diff, and that is the agent's work (actions/git.md).
It only reads git (see gitread) and lists the pending files, with the ones that must stay out of
every commit set apart, and says which form the messages take.
"""

import fnmatch
import os
import re

from . import cmd_check, gitread, layout, state

BEST_PRACTICE = ("best practice: an imperative subject (\"Add...\", \"Stop...\"), capitalised, "
                 "about 50 characters, no full stop, no body, nothing about time (dates, today, tomorrow)")
# Run-time output that is not meant for the repository: a .gitignore entry, never a commit.
ARTEFACTS = ("bin", "obj", "node_modules", "__pycache__", ".vs", ".idea", "TestResults",
             "*.log", "*.pyc", "*.user", "*.suo", "*.db", "*.sqlite", "*.tmp", ".DS_Store")
# Names that may hold credentials. Listed by name for the developer; never read or printed.
SECRETS = (".env", ".env.*", "*.env", "*.pem", "*.key", "*.pfx", "*.p12", "*.jks", "*.keystore",
           "*.kdbx", "id_rsa*", "id_ecdsa*", "id_ed25519*", "*secret*", "*credential*",
           "*password*", "appsettings*.json", "web.config", "connectionstrings*")
LARGE = 1024 * 1024  # bytes
SNIFF = 8000  # bytes read to tell a binary file, as git does
WORDS = {"M": "modified", "A": "new", "D": "deleted", "R": "renamed", "C": "copied",
         "T": "type changed", "?": "new"}


def run(args, out):
    """Arguments are ignored: `--build` and `--all` belong to the grouping this command no
    longer does, and old documents still pass them."""
    root = layout.repo_root()
    files = pending(root)
    if not files:
        out.say("nothing to commit: the working tree is clean")
        return 0

    conflicted = [f for f in files if f["conflicted"]]
    kept, listed = [], []
    for entry in files:
        reason = None if entry["conflicted"] else keep_out(root, entry["path"])
        (kept if reason else listed).append((entry, reason))

    out.say("%d file%s pending in %s. Europa never commits: group them by change, one commit "
            "each, and give the developer the commands (actions/git.md)."
            % (len(files), "" if len(files) == 1 else "s", root))
    out.say("")
    out.say("message form: %s" % message_form(root))
    out.say("")
    if conflicted:
        out.say("a merge is under way: settle these first (actions/resolve.md)")
        for entry in conflicted:
            out.say("  %s" % entry["path"])
        out.say("")
    rest = [entry for entry, _ in listed if not entry["conflicted"]]
    if rest:
        out.say("to commit:")
        for entry in rest:
            out.say("  %-14s %s" % (describe(entry), shown(entry)))
        out.say("")
    if kept:
        out.say("keep out of every commit (the developer decides; never read or print them):")
        for entry, reason in kept:
            out.say("  %-14s %s    %s" % (describe(entry), shown(entry), reason))
        out.say("")
    if any(e["staged"] for e in files):
        out.say("some files are already staged. `git commit -- <paths>` takes only the paths it "
                "names, so each commit stays its own.")
    return 0


def pending(root):
    """Every changed or untracked file, one entry each: its path, the path it was renamed from,
    git's two-letter code, and whether it is staged, partly staged or in conflict."""
    raw = gitread.read(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    entries = raw.split("\0")
    found, i = [], 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        origin = None
        if code[0] in "RC":  # the next entry is the name it came from
            origin = entries[i]
            i += 1
        x, y = code
        found.append({
            "path": path, "from": origin, "code": code,
            "conflicted": "U" in code or code in ("AA", "DD"),
            "staged": x not in " ?",
            "partly": x not in " ?" and y != " ",
        })
    return found


def describe(entry):
    if entry["conflicted"]:
        return "conflicted"
    x, y = entry["code"]
    word = WORDS.get(x if x not in " ?" else y, "changed")
    if entry["partly"]:
        return word + ", part staged"
    if entry["staged"]:
        return word + ", staged"
    return word


def shown(entry):
    return "%s -> %s" % (entry["from"], entry["path"]) if entry["from"] else entry["path"]


def keep_out(root, path):
    """Why a file must stay out of every suggested commit, or None. Secrets are judged by name
    alone, so their contents are never opened."""
    parts = path.split("/")
    name = parts[-1].lower()
    for pattern in SECRETS:
        if fnmatch.fnmatch(name, pattern.lower()):
            return "may hold secrets"
    for part in parts:
        for pattern in ARTEFACTS:
            if fnmatch.fnmatch(part, pattern):
                return "run-time output: add `%s` to .gitignore" % pattern
    owner = _teammate(root, path)
    if owner:
        return "%s's build: theirs to commit" % owner
    full = os.path.join(root, path)
    if os.path.isfile(full):
        size = os.path.getsize(full)
        if size > LARGE:
            return "large (%.1f MB)" % (size / LARGE)
        with open(full, "rb") as fh:
            if b"\0" in fh.read(SNIFF):
                return "binary"
    return None


def _teammate(root, path):
    """The owner of the build a document belongs to, when that is someone else."""
    dev = os.path.relpath(layout.dev_root(root), root).replace(os.sep, "/")
    if not path.lower().startswith(dev.lower() + "/"):
        return None
    build = path[len(dev) + 1:].split("/")[0]
    if not os.path.isdir(layout.build_dir(root, build)):
        return None
    try:
        fm, _ = state.read(layout.state_path(root, build))
    except (OSError, state.StateError):
        return None
    owner, me = fm.get("owner", "").strip(), layout.current_user(root)
    return owner if owner and me and owner != me else None


def message_form(root):
    """The brief's `commits` fact when the project records one; best practice otherwise. The
    history is never copied: it holds whatever was written before anyone agreed a form."""
    value = cmd_check.brief_facts(root).get("commits", "")
    if cmd_check._blank(value):
        return BEST_PRACTICE
    ticked = re.search(r"`([^`]+)`", value)
    form = (ticked.group(1) if ticked else value).strip()
    return "%s  (the brief's `commits` fact); the rest by best practice, no body, nothing about time" % form
