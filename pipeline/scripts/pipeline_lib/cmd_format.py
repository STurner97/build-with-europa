"""format [build] [--upgrade] [--dry-run] -- bring documents to the current templates' layout.

Structure only. Sections are put in the templates' order, a heading the templates renamed gets
its new name, and a required section a document lacks is added, marked as not recorded. No
sentence anyone wrote is changed: a section moves whole, under its own heading. The templates
are the one source of the layout, so a template change and this command cannot disagree.

--upgrade also moves the build to the current format, so the checks added since apply to it.
Without it a finished build keeps the format it was written to, and the rules that came with it.
"""

import os
import re

from . import cmd_check, docs, layout, model, state

PLACEHOLDER = "_Not recorded: added by pipeline format._"
NUMBERING = re.compile(r"^\d+(\.\d+)*[a-z]?\.?\s+")


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    builds = wanted or layout.builds(root)
    dry = "--dry-run" in args
    upgrade = "--upgrade" in args

    changed = 0
    for build in builds:
        changed += _format_build(root, build, dry, upgrade, out)
    if not changed:
        out.say("already in the current layout")
    elif dry:
        out.say("dry run: nothing written")
    return 0


def _format_build(root, build, dry, upgrade, out):
    changed = 0
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    _, template_body = state.parse(docs.template("0-build.md", {}))
    new_body, notes = restructure(body, template_body)
    if upgrade and str(fm.get("format")) != str(model.FORMAT):
        notes.append("format %s -> %s" % (fm.get("format", "1"), model.FORMAT))
        fm["format"] = str(model.FORMAT)
    if notes:
        changed += _report(root, path, notes, out)
        if not dry:
            state.write(path, fm, new_body)

    if fm.get("size") == "small":
        return changed
    for phase in model.PHASES:
        path = layout.phase_path(root, build, phase)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new, notes = restructure(text, docs.template("%s.md" % phase, {}),
                                 _brought_in(root, fm, phase))
        if notes:
            changed += _report(root, path, notes, out)
            if not dry:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new)
    return changed


def _brought_in(root, fm, phase):
    """Optional sections a build still in progress takes on. A deployed build not yet live goes
    live under the go-live precheck, so its publish document needs the table it reads."""
    if (phase == "5-publish" and phase not in fm.get("signed_off", [])
            and cmd_check.delivery(cmd_check.brief_facts(root)) == "deploy"):
        return {"Also in this commit"}
    return set()


def _report(root, path, notes, out):
    rel = os.path.relpath(path, root)
    for note in notes:
        out.say("%s: %s" % (rel, note))
    return 1


def restructure(text, template, bring_in=()):
    """The text in the template's layout, and a note per change. No change gives the text back.
    An optional section named in bring_in is added as the template has it, prompts removed."""
    notes = []
    head, sections = _split(text.split("\n"), 2)
    _, wanted = _split(state.strip_comments(template).split("\n"), 2)
    children = {}
    for section in wanted:
        _, subs = _split(section[1:], 3)
        children[_key(_title(section[0]))] = [_title(sub[0]) for sub in subs]
    order = [_title(s[0]) for s in wanted]
    templated = {_key(_title(s[0])): s for s in wanted if _title(s[0]) in bring_in}

    sections = [_renamed(s, 2, notes) for s in sections]
    sections = [_children(s, children.get(_key(_title(s[0])), []), notes) for s in sections]
    result = _arrange(sections, order, 2, notes, templated)
    if not notes:
        return text, []
    return _join(head, result), notes


def _children(section, wanted, notes):
    """Subsections of a known parent, arranged the same way."""
    if not wanted:
        return section
    intro, subs = _split(section[1:], 3)
    subs = [_renamed(s, 3, notes) for s in subs]
    arranged = _arrange(subs, wanted, 3, notes)
    if arranged == subs:
        return [section[0]] + intro + [l for s in subs for l in s]
    while intro and not intro[0].strip():
        intro = intro[1:]
    return [section[0], ""] + _join_lines(intro, arranged)


def _arrange(sections, order, level, notes, templated=None):
    """Known sections in template order; unknown ones stay after the known one they followed."""
    keys = [_key(t) for t in order]
    leading, groups = [], {}
    current = None
    for section in sections:
        key = _key(_title(section[0]))
        if key in keys and key not in groups:
            groups[key] = [section]
            current = key
        elif current is None:
            leading.append(section)
        else:
            groups[current].append(section)

    result = list(leading)
    for title, key in zip(order, keys):
        if key in groups:
            result.extend(groups[key])
        elif key in (templated or {}):
            lines = [templated[key][0], ""] + [l for l in templated[key][1:] if l.strip()]
            result.append(lines + [""])
            notes.append("added %s %s" % ("#" * level, title))
        elif title not in model.OPTIONAL_SECTIONS:
            result.append(["%s %s" % ("#" * level, title), "", PLACEHOLDER, ""])
            notes.append("added %s %s" % ("#" * level, title))

    present = [_key(_title(s[0])) for s in sections if _key(_title(s[0])) in keys]
    if present != [k for k in keys if k in present]:
        notes.append("put the %s sections in template order" % ("#" * level))
    return result


def _renamed(section, level, notes):
    title = _title(section[0])
    new = model.HEADING_ALIASES.get(title)
    if not new:
        return section
    notes.append("renamed %s %s -> %s" % ("#" * level, title, new))
    return ["%s %s" % ("#" * level, new)] + section[1:]


def _split(lines, level):
    """(lines before the first heading of this level, [section lines]) -- code blocks skipped."""
    marker = "#" * level + " "
    head, sections, fenced = [], [], False
    for line in lines:
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith(marker):
            sections.append([line])
        elif sections:
            sections[-1].append(line)
        else:
            head.append(line)
    return head, sections


def _title(heading):
    return heading.lstrip("#").strip()


def _key(title):
    """Headings match ignoring case, numbering and dash style: '2.4 Data' is 'Data'."""
    title = NUMBERING.sub("", title.strip())
    return re.sub(r"\s+", " ", title.replace("–", "—").replace(" - ", " — ")).lower()


def _join(head, sections):
    return "\n".join(_join_lines(head, sections))


def _join_lines(head, sections):
    """Sections end with one blank line between them; the document ends with one newline."""
    lines = _trim(head) + [""] if _trim(head) else []
    for section in sections:
        lines += _trim(section) + [""]
    return lines


def _trim(lines):
    lines = list(lines)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines
