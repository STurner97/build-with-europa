"""history <path|word>... [--build <build>] -- earlier builds that worked in the same area, so a
new build reads what they decided, built and left out before it proposes anything.

A build matches when a file it changed contains a term, or when one of its documents does,
case ignored. The files a build changed are those changed outside docs/development between the
first commit of its folder and the commit it was accepted at, or while it has none, the last
commit of its folder. Builds that ran at the same time share commits, so a match can be a
neighbour's file: one build read too many costs little, one missed costs a decision reopened.
Builds come newest first, by their latest commit, because a later decision overrides an
earlier one. It reads; it decides nothing.
"""

import os
import re

from . import argv, gitread, layout, model, state

SHOWN_FILES = 5
TITLE_PREFIX = re.compile(r"^Build\s+\S+\s+[—-]+\s*")
GENERATED = re.compile(r"<!-- (pipeline|europa):(\w+) -->.*?<!-- /\1:\2 -->", re.S)
OUTSIDE_BUILDS = ":(exclude)docs/development"


def run(args, out):
    root = layout.repo_root()
    asking = argv.value(args, "--build")
    terms = [t for t in argv.without(args, "--build") if not t.startswith("-")]
    if not terms:
        out.usage("history <path|word>... [--build <build>]")
        return 2
    if asking is None:
        try:
            asking = layout.current_build(root)
        except layout.LayoutError:
            asking = None

    terms = [_term(root, t) for t in terms]
    commits = _commits_by_build(root)
    found = []
    for build in _newest_first(layout.builds(root), commits):
        if build == asking:
            continue
        files = [f for f in _changed(root, build, commits.get(build, []))
                 if any(t.file in f.lower() for t in terms)]
        documents = _documents(root, build, terms)
        if files or documents:
            found.append((build, files, documents))

    wanted = ", ".join(t.given for t in terms)
    if not found:
        out.say("no earlier build changed a file or wrote a document matching: %s" % wanted)
        return 0
    out.say("builds that worked on %s, newest first%s"
            % (wanted, " (leaving out %s)" % asking if asking else ""))
    for build, files, documents in found:
        _report(root, build, files, documents, out)
    return 0


class _Term:
    """What a term is matched against: a changed file's path, and a document's words. A file is
    named in prose by its name alone, so documents are searched for that."""

    def __init__(self, given, file, prose):
        self.given, self.file, self.prose = given, file, prose


def _term(root, given):
    path = given.rstrip("/")
    if os.path.exists(path):
        path = os.path.relpath(os.path.abspath(path), root).replace(os.sep, "/")
    if path.startswith("./"):
        path = path[2:]
    name = path.rsplit("/", 1)[-1]
    prose = name if "/" in path and "." in name else path
    return _Term(given, path.lower(), prose.lower())


def _commits_by_build(root):
    """Each build's commits to its own folder as (position in the log, hash), newest first, from
    one walk of the history."""
    listed = gitread.read(root, "log", "--format=%x00%H", "--name-only", "--", "docs/development",
                          tolerate_failure=True)
    found = {}
    for position, entry in enumerate(listed.split("\0")[1:]):
        lines = [l for l in entry.splitlines() if l.strip()]
        for build in {l.split("/")[2] for l in lines[1:] if l.count("/") >= 3}:
            found.setdefault(build, []).append((position, lines[0]))
    return found


def _newest_first(builds, commits):
    """By each build's latest commit to its folder; one never committed is the newest of all."""
    def key(build):
        mine = commits.get(build)
        return mine[0][0] if mine else -1
    return sorted(reversed(builds), key=key)


def _changed(root, build, commits):
    """Every file the build's commits changed, outside the build documents."""
    if not commits:
        return []
    end = _state(root, build)[0].get("accepted") or ""
    if not end or not gitread.read(root, "rev-parse", "--verify", "-q", end + "^{commit}",
                                   tolerate_failure=True).strip():
        end = commits[0][1]
    parent = gitread.read(root, "rev-parse", "--verify", "-q", commits[-1][1] + "^",
                          tolerate_failure=True).strip()
    span = ["%s..%s" % (parent, end)] if parent else [end]
    listed = gitread.read(root, "log", "--format=", "--name-only", *span, "--", ".",
                          OUTSIDE_BUILDS, tolerate_failure=True)
    return sorted({line for line in listed.splitlines() if line.strip()})


def _documents(root, build, terms):
    """(path, lines naming a term) for each of the build's documents that names one."""
    hits = []
    for path in _markdown(layout.build_dir(root, build)):
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = state.strip_comments(GENERATED.sub("", fh.read())).lower()
        count = sum(1 for line in text.splitlines() if any(t.prose in line for t in terms))
        if count:
            hits.append((path, count))
    return hits


def _markdown(folder):
    found = []
    for here, dirs, files in os.walk(folder):
        dirs.sort()
        found += [os.path.join(here, f) for f in sorted(files) if f.endswith(".md")]
    return found


def _state(root, build):
    try:
        return state.read(layout.state_path(root, build))
    except (OSError, state.StateError):
        return {}, ""


def _report(root, build, files, documents, out):
    fm, body = _state(root, build)
    if fm.get("status") == "abandoned":
        standing = "abandoned"
    elif model.finished(fm):
        standing = "finished"
    else:
        standing = "in progress, %s" % (fm.get("phase") or "phase unknown")
    title = TITLE_PREFIX.sub("", state.title_of(body))
    folder = layout.build_dir(root, build)
    out.say("")
    out.say("%s/  %s%s" % (os.path.relpath(folder, root).replace(os.sep, "/"), standing,
                           ": " + title if title else ""))
    if files:
        more = len(files) - SHOWN_FILES
        out.say("  changed  %s%s" % (", ".join(files[:SHOWN_FILES]),
                                     ", and %d more" % more if more > 0 else ""))
    if documents:
        out.say("  read     %s" % ", ".join(
            "%s (%d)" % (os.path.relpath(p, folder).replace(os.sep, "/"), n) for p, n in documents))
    else:
        out.say("  read     no document names it; start with the design and the code document")
