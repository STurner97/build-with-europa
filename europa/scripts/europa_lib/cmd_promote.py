"""promote [build] [--slug <slug>] -- turn a lite build into a build made of iterations.

A lite build is one piece of work (plans/lite-builds.md). When scope or design shows the work
has parts the developer would want to run and judge separately, promotion makes it a build made
of iterations (L4): `1-scope.md` stays where it is and gains what that kind of build keeps in
it, and a design already begun moves into the first iteration's folder. Only during scope and
design: once code starts, the build stays lite. Nothing turns a build back into a lite one.

The files are moved, not committed: the developer commits, as always.
"""

import os
import re
import textwrap

from . import cmd_index, cmd_new, docs, layout, model, nested, state

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LITE_HEADER = re.compile(r"^\|\s*#\s*\|\s*Requirement\s*\|\s*Accepted by\s*\|\s*$")
ROW = re.compile(r"^\|\s*[MSC]\d+\s*\|")
# The value a requirement row's new Agreed cell takes when the lite scope was signed off: the
# developer agreed every row, as a whole, at that sign-off (L3). No date was recorded per row.
AGREED_AS_A_WHOLE = "with the scope"
USAGE = "promote [build] [--slug <slug>]"
DATED_ENTRY = re.compile(r"^\s*[-*]\s+[*_]*\d{4}-\d{2}-\d{2}")
COMMENT = re.compile(r"<!--.*?-->", re.S)


def run(args, out):
    slug = _flag(args, "--slug")
    rest = _without_flag(args, "--slug")
    wanted = [a for a in rest if not a.startswith("-")]
    root = layout.repo_root()
    build = wanted[0] if wanted else layout.current_build(root)
    path = layout.state_path(root, build)
    fm, body = state.read(path)

    problem = _refusal(root, build, fm)
    if problem:
        out.fail(problem)
        return 1
    slug = slug or build.rsplit(".", 1)[-1]
    if not SLUG_RE.match(slug):
        out.fail("the iteration's slug must be lowercase words joined by hyphens: %r "
                 "(give one with --slug)" % slug)
        return 1

    today = state.today()
    scope_signed = "1-scope" in fm.get("signed_off", [])
    designing = fm.get("phase") == "2-design"
    design_was_signed = "2-design" in fm.get("signed_off", [])

    scope = layout.phase_path(root, build, "1-scope")
    if os.path.exists(scope):
        _promote_scope(scope, scope_signed, today)

    name = None
    if designing:
        name = "%s-%s" % (nested.next_number(root, build), slug)
        os.makedirs(layout.iteration_dir(root, build, name))
        moved = os.path.join(layout.iteration_dir(root, build, name), "2-design.md")
        design = layout.phase_path(root, build, "2-design")
        if os.path.exists(design):
            os.rename(design, moved)
            _log(moved, "- **%s** — moved here when the build was promoted to one made of "
                        "iterations. The design still covers the whole scope: set takes:, "
                        "and plan features in place of the Checks table" % today)
        else:
            nested.create_doc(root, build, "2-design", name)
        title = re.sub(r"^#\s*Build\s+\S+\s+—\s*", "", body.strip().split("\n")[0]) or slug
        text = docs.template("iteration/0-iteration.md", {
            "ITERATION": name,
            "BUILD": build,
            "TITLE": title,
            "GATE": model.ITERATION_GATES["2-design"],
            "NEXT": "choose what this iteration takes from the scope (takes:), and write its "
                    "feature plan",
            "DATE": today,
        })
        with open(layout.iteration_state_path(root, build, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    fm = _build_state(fm, name, scope_signed)
    body = _build_body(body, today, name)
    state.write(path, fm, body)
    cmd_index.run([], cmd_new._quiet(out))

    out.say("promoted %s to a build made of iterations (format %d)" % (build, model.FORMAT_ITERATIONS))
    out.say("1-scope.md: requirements gained an Agreed column (%s), and an Iteration plan"
            % (AGREED_AS_A_WHOLE if scope_signed else "proposed: the developer agrees each row"))
    if name:
        out.say("moved 2-design.md to %s/, now iteration %s, phase 2-design" % (name, name))
        if design_was_signed:
            out.say("cleared the design's sign-off: the iteration's design is approved again, "
                    "for what it takes")
        out.say("gate: %s" % model.ITERATION_GATES["2-design"])
        out.say("model: %s" % model.PHASE_MODELS["2-design"])
    else:
        out.say("gate: %s" % model.BUILD_GATES["1-scope"])
        out.say("model: %s" % model.PHASE_MODELS["1-scope"])
    out.say("next: %s" % fm["next"])
    return 0


def _refusal(root, build, fm):
    if not model.is_lite(fm):
        return "%s is not a lite build; only a lite build is promoted" % build
    if fm.get("status") == "abandoned":
        return "%s is abandoned; start a new build instead (europa new <slug>)" % build
    # entering code makes 3-code.md, and going back never removes it: the one record that code
    # started which survives a reopen to design or scope
    later = model.LITE_PHASES[2:]
    started = fm.get("phase") not in ("1-scope", "2-design") \
        or any(os.path.exists(layout.phase_path(root, build, p)) for p in later) \
        or any(p in later for p in fm.get("signed_off", [])) or fm.get("accepted")
    if started:
        return ("%s has started code, so it stays a lite build: promotion is only during scope "
                "and design. Work that needs another iteration is a new build" % build)
    return None


def _promote_scope(path, signed, today):
    """The scope of a build made of iterations: an Agreed column, and an Iteration plan."""
    agreed = AGREED_AS_A_WHOLE if signed else "proposed"
    lines, out, header = _read(path).split("\n"), [], False
    for line in lines:
        if LITE_HEADER.match(line):
            out.append(line.rstrip() + " Agreed |")
            header = True
            continue
        if header and re.match(r"^\|(-+\|){3}\s*$", line.strip()):
            out.append("|---|---|---|---|")
            header = False
            continue
        header = False
        if ROW.match(line) and len([c for c in line.strip().split("|")]) == 5:
            out.append(line.rstrip() + " %s |" % agreed)
            continue
        out.append(line)
    text = "\n".join(out)
    plan = ("## Iteration plan\n\n<!-- Which requirements each planned iteration takes. Not part "
            "of the sign-off: edit it\n     freely as the work goes on. Every requirement above "
            "must be met by some iteration\n     before publish. -->\n\n"
            "| Iteration | Takes | Status |\n|---|---|---|\n\n")
    if re.search(r"^## Decisions", text, re.M):
        text = re.sub(r"^## Decisions", lambda m: plan + m.group(0), text, count=1, flags=re.M)
    else:
        text = re.sub(r"^## Edit log", lambda m: plan + m.group(0), text, count=1, flags=re.M)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_swap_prompts(text, "lite/1-scope.md", "build/1-scope.md"))
    _log(path, "- **%s** — promoted to a build made of iterations: the requirements gained an "
               "Agreed column (%s), and an Iteration plan was added"
         % (today, "agreed with the scope at its sign-off" if signed else "proposed"))


def _build_state(fm, name, scope_signed):
    """The build's state as a build made of iterations: the build's level only."""
    signed = ["1-scope"] if scope_signed else []
    new = {}
    for key, value in fm.items():
        new[key] = value
        if key == "build":
            new["iteration"] = name or ""
    new["format"] = str(model.FORMAT_ITERATIONS)
    new["signed_off"] = signed
    by = [e for e in fm.get("signed_off_by", []) if e.split("=", 1)[0] in signed]
    if by:
        new["signed_off_by"] = by
    else:
        new.pop("signed_off_by", None)
    reopened = [p for p in fm.get("reopened", []) if p == "1-scope"]
    if reopened:
        new["reopened"] = reopened
    else:
        new.pop("reopened", None)
    for key in ("step", "accepted", "forced"):
        new.pop(key, None)
    if name:
        new["phase"] = "iterating"
        new["status"] = "in-progress"
        new["gate"] = model.BUILD_GATES["iterating"]
        new["next"] = "iteration %s: choose what it takes, and write its feature plan" % name
    else:
        new["phase"] = "1-scope"
        new["status"] = "in-progress"
        new["gate"] = model.BUILD_GATES["1-scope"]
        new["next"] = ("put each requirement to the developer to agree row by row (the Agreed "
                       "column), then sign off the scope")
    state.touch(new)
    return new


def _build_body(body, today, name):
    """The state file's prose: the build-made-of-iterations reading line, and the change."""
    body = _swap_prompts(body, "lite/0-build.md", "build/0-build.md")
    body = re.sub(r"\*\*Read this file first\.\*\*.*?\n\n",
                  "**Read this file first.** It says where this build stands and which iteration "
                  "is in progress.\nThat iteration's own state is in its folder's "
                  "`0-iteration.md`.\n\n", body, count=1, flags=re.S)
    line = _wrap("- **%s** — promoted from a lite build to one made of iterations%s; see "
                 "1-scope.md's edit log." % (today, ", its design moved to %s" % name if name
                                             else "")) + "\n"
    match = re.search(r"^## What changed during the build\n", body, re.M)
    if not match:
        return body.rstrip("\n") + "\n\n## What changed during the build\n\n" + line
    end = re.search(r"^## ", body[match.end():], re.M)
    cut = match.end() + end.start() if end else len(body)
    section = body[match.end():cut].rstrip("\n")
    return body[:match.end()] + section + "\n\n" + line + "\n" + body[cut:].lstrip("\n")


def _wrap(line):
    """A list item hard-wrapped at 95 columns, as every document is."""
    return "\n".join(textwrap.wrap(line, 95, subsequent_indent="  ", break_long_words=False,
                                   break_on_hyphens=False))


def _log(path, line):
    """Add a dated line to a document's Edit log, after its last dated entry."""
    lines = _read(path).split("\n")
    heading = next((i for i, l in enumerate(lines) if re.match(r"^## Edit log", l)), None)
    entry = _wrap(line).split("\n")
    if heading is None:
        lines += ["", "## Edit log", ""] + entry
    else:
        end = next((i for i in range(heading + 1, len(lines)) if lines[i].startswith("## ")),
                   len(lines))
        at = heading + 1
        for i in range(heading + 1, end):
            if DATED_ENTRY.match(lines[i]):
                at = i + 1
                while at < end and lines[at].startswith("  ") and lines[at].strip():
                    at += 1  # a wrapped entry's continuation lines
        if at == heading + 1:
            lines[at:at] = [""] + entry
        else:
            lines[at:at] = entry
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def _prompts(template):
    """A template's HTML comments, by the heading each follows ("" before the first)."""
    found, heading = {}, ""
    text = docs.template(template, {})
    for part in re.split(r"(<!--.*?-->)", text, flags=re.S):
        if COMMENT.fullmatch(part):
            if not re.fullmatch(r"<!--\s*/?[\w-]+:nav\s*-->", part):  # the nav fences
                found.setdefault(heading, part)
        else:
            headings = re.findall(r"^#{2,4} .*$", part, re.M)
            if headings:
                heading = headings[-1].strip()
    return found


def _swap_prompts(text, lite, full):
    """Where a lite template's prompt is still in the document, word for word, put the full
    template's prompt under the same heading in its place: the lite one now says what is untrue.
    A prompt with no counterpart, or one the agent has already rewritten, is left alone."""
    old, new = _prompts(lite), _prompts(full)
    for heading, comment in old.items():
        if heading in new and new[heading] != comment and comment in text:
            text = text.replace(comment, new[heading], 1)
    return text


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _flag(args, name):
    if name in args:
        at = args.index(name)
        return args[at + 1] if at + 1 < len(args) else ""
    return None


def _without_flag(args, name):
    if name not in args:
        return args
    at = args.index(name)
    return args[:at] + args[at + 2:]
