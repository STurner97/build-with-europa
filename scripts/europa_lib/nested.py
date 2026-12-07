"""Builds made of iterations: what phase, signoff, iteration, next and evidence share.

A build's own phases are 1-scope and 5-publish, with iterating between them. Each iteration runs
2-design, 3-code and 4-review in its own folder, and only one iteration is in progress at a time:
the one the build's iteration: names. An iteration is done when its review is signed off, or when
it was abandoned.
"""

import os

from . import layout, model, state


def level(phase):
    """build or iteration, for a phase of a build made of iterations; None for anything else."""
    if phase in model.BUILD_PHASES:
        return "build"
    if phase in model.ITERATION_PHASES:
        return "iteration"
    return None


def current(fm):
    """The iteration in progress, as the build's state file names it, or None."""
    return (fm.get("iteration") or "").strip() or None


def read_iteration(root, build, name):
    return state.read(layout.iteration_state_path(root, build, name))


def adopters(root):
    """{old flat build: the build of iterations adopting it}, for adoptions still waiting to go
    live: an adopting build that finished has closed its adopted builds."""
    found = {}
    for build in layout.builds(root):
        try:
            fm, _ = state.read(layout.state_path(root, build))
        except (OSError, state.StateError):
            continue
        if model.has_iterations(fm) and not model.finished(fm) \
                and fm.get("status") != "abandoned":
            for old in fm.get("adopted", []):
                found.setdefault(old, build)
    return found


def done(ifm):
    return "4-review" in ifm.get("signed_off", []) or ifm.get("status") == "abandoned"


def each_iteration(root, build):
    """(name, front matter, body) for each iteration whose state file reads, in number order."""
    for name in layout.iterations(root, build):
        try:
            ifm, ibody = read_iteration(root, build, name)
        except (OSError, state.StateError):
            continue
        yield name, ifm, ibody


def unfinished(root, build):
    """Iterations not yet done, in number order. Normally none, or the one in progress."""
    return [name for name, ifm, _ in each_iteration(root, build) if not done(ifm)]


def next_number(root, build):
    numbers = [int(n.split("-", 1)[0]) for n in layout.iterations(root, build)]
    return "%02d" % (max(numbers) + 1 if numbers else 1)


def doc_path(root, build, phase, iteration=None):
    """A phase's document: the build's own for 1-scope and 5-publish, the iteration's otherwise."""
    if level(phase) == "iteration":
        return os.path.join(layout.iteration_dir(root, build, iteration), "%s.md" % phase)
    return os.path.join(layout.build_dir(root, build), "%s.md" % phase)


def create_doc(root, build, phase, iteration=None):
    """The phase's document from its template, unless it exists. Returns its path if created.
    Its navigation fence is filled by the index run that follows."""
    path = doc_path(root, build, phase, iteration)
    if os.path.exists(path):
        return None
    folder = "iteration" if level(phase) == "iteration" else "build"
    from . import docs
    text = docs.template("%s/%s.md" % (folder, phase), {"ID": build, "ITERATION": iteration or ""})
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def working(root, build, fm):
    """Where the work is now: (state path, front matter, body, phase, iteration name or None).
    The in-progress iteration while the build is iterating, else the build itself."""
    name = current(fm)
    if fm.get("phase") == "iterating" and name:
        path = layout.iteration_state_path(root, build, name)
        ifm, ibody = state.read(path)
        return path, ifm, ibody, ifm.get("phase"), name
    path = layout.state_path(root, build)
    _, body = state.read(path)
    return path, fm, body, fm.get("phase"), None


def phase_list():
    """Every phase of a build made of iterations, in the order the whole process runs."""
    return ["1-scope"] + model.ITERATION_PHASES + ["5-publish"]
