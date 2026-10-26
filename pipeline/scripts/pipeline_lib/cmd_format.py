"""format [build | version] [--dry-run] | format --upgrade <old build> --version <name>

Structure only. Sections are put in the templates' order, a heading the templates renamed gets
its new name, and a required section a document lacks is added, marked as not recorded. No
sentence anyone wrote is changed: a section moves whole, under its own heading. The templates
are the one source of the layout, so a template change and this command cannot disagree.

--upgrade moves a build written before versions (docs/development/<id>.<slug>/) into a version:
the folder becomes docs/development/<version>/<NN>-<slug>/, its front matter loses the keys
versions replaced, links out of the folder gain the extra ../, and a build that had reached
publish ends at review, reviewed. Its 5-publish.md stays beside it for the publish step to fold
into the version document; nothing in it is rewritten by a script.
"""

import os
import re

from . import cmd_index, cmd_version, docs, layout, model, state

PLACEHOLDER = "_Not recorded: added by pipeline format._"
NUMBERING = re.compile(r"^\d+(\.\d+)*[a-z]?\.?\s+")
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
OLD_COMPOSITE = re.compile(r"^[A-Z]+\d{6}\.%s\.\d{2,}[.-](%s)$" % (SLUG, SLUG))
OLD_LEGACY = re.compile(r"^\d{2}-(%s)$" % SLUG)
# Front matter versions replaced: the version is the folder, and a version, not a build, has a
# type and goes live.
RETIRED_KEYS = ("size", "version", "stage")


def run(args, out):
    root = layout.repo_root()
    dry = "--dry-run" in args
    if "--upgrade" in args:
        return _upgrade(root, args, dry, out)
    wanted = [a for a in args if not a.startswith("-")]
    targets = wanted or [t for v in layout.versions(root) for t in [v] + layout.builds_in(root, v)]

    changed = 0
    for target in targets:
        changed += _format_build(root, target, dry, out) if "/" in target else \
            _format_version(root, target, dry, out)
    if not changed:
        out.say("already in the current layout")
    elif dry:
        out.say("dry run: nothing written")
    return 0


def _format_version(root, version, dry, out):
    path = layout.version_path(root, version)
    fm, body = state.read(path)
    name = "version-small.md" if fm.get("type") == "small" else "version.md"
    _, template_body = state.parse(docs.template(name, {}))
    new_body, notes = restructure(body, template_body)
    if notes:
        if not dry:
            state.write(path, fm, new_body)
        return _report(root, path, notes, out)
    return 0


def _format_build(root, build, dry, out):
    changed = 0
    path = layout.state_path(root, build)
    fm, body = state.read(path)
    _, template_body = state.parse(docs.template("0-build.md", {}))
    new_body, notes = restructure(body, template_body)
    if notes:
        changed += _report(root, path, notes, out)
        if not dry:
            state.write(path, fm, new_body)
    for phase in model.PHASES:
        path = layout.phase_path(root, build, phase)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new, notes = restructure(text, docs.template("%s.md" % phase, {}))
        if notes:
            changed += _report(root, path, notes, out)
            if not dry:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new)
    return changed


def old_builds(root):
    """Build folders from before versions, directly under docs/development."""
    dev = layout.dev_root(root)
    if not os.path.isdir(dev):
        return []
    return sorted(n for n in os.listdir(dev)
                  if os.path.isfile(os.path.join(dev, n, "0-build.md")))


def _upgrade(root, args, dry, out):
    wanted = [a for i, a in enumerate(args) if not a.startswith("-")
              and (i == 0 or args[i - 1] != "--version")]
    version = _flag(args, "--version")
    found = old_builds(root)
    if not wanted or not version:
        if not found:
            out.say("nothing to upgrade: no builds from before versions")
            return 0
        out.say("builds from before versions; move each into the version it goes live with:")
        for name in found:
            out.say("  pipeline format --upgrade %s --version <name>" % name)
        out.say("the developer names the version; the branch name is the usual start")
        return 0 if not wanted else 2

    old = wanted[0]
    if old not in found:
        out.fail("no build from before versions named %s (have: %s)"
                 % (old, ", ".join(found) or "none"))
        return 1
    match = OLD_COMPOSITE.match(old) or OLD_LEGACY.match(old)
    if not match:
        out.fail("cannot tell %s's name from its folder; move it by hand" % old)
        return 1
    if not layout.NAME_RE.match(version):
        out.fail("a version name is lowercase words joined by hyphens: %r" % version)
        return 1
    source = os.path.join(layout.dev_root(root), old)
    fm, body = state.read(os.path.join(source, "0-build.md"))
    if fm.get("size") == "small":
        out.fail("%s is a small build; start a small version (pipeline version new <name> "
                 "--small) and carry its record across by hand" % old)
        return 1

    vpath = layout.version_path(root, version)
    if os.path.exists(vpath):
        vfm, _ = state.read(vpath)
        if not layout.in_progress(vfm):
            out.fail("version %s is no longer in progress; choose another" % version)
            return 1
    else:
        taken = cmd_version.name_taken(root, version)
        if taken:
            out.fail(taken)
            return 1
    build = layout.next_build(root, version, match.group(1))
    target = layout.build_dir(root, build)
    if dry:
        out.say("dry run: would move %s -> %s" % (layout.rel(root, source), layout.rel(root, target)))
        return 0

    if not os.path.exists(vpath):
        os.makedirs(os.path.dirname(vpath), exist_ok=True)
        text = docs.template("version.md", {
            "VERSION": version, "BRANCH": layout.current_branch(root),
            "FORMAT": str(model.FORMAT), "GATE": model.GATES["publish"],
            "NEXT": "fold each build's old 5-publish.md into this document, then publish",
            "DATE": state.today()})
        vfm, vbody = state.parse(text)
        if fm.get("owner"):
            vfm["owner"] = fm["owner"]
        state.write(vpath, vfm, vbody)
        out.say("created %s" % layout.rel(root, vpath))

    os.rename(source, target)
    out.say("moved %s -> %s" % (layout.rel(root, source), layout.rel(root, target)))
    _upgrade_state(root, build, fm, body, out)
    for name in sorted(os.listdir(target)):
        if name.endswith(".md"):
            _relink(root, os.path.join(target, name), out)
    for changed in cmd_index.refresh(root, version):
        out.say("updated %s" % changed)
    if os.path.exists(os.path.join(target, "5-publish.md")):
        out.say("next: fold %s into %s (go-live checklist, release notes, live checks, rolling "
                "back), then delete it" % (layout.rel(root, os.path.join(target, "5-publish.md")),
                                          layout.rel(root, vpath)))
    leftovers = [n for n in ("README.md", "VERSIONS.md")
                 if os.path.exists(os.path.join(layout.dev_root(root), n))]
    if leftovers and not old_builds(root):
        out.say("note: docs/development/%s %s no longer generated; delete %s once read"
                % (" and ".join(leftovers), "are" if len(leftovers) > 1 else "is",
                   "them" if len(leftovers) > 1 else "it"))
    return 0


def _upgrade_state(root, build, fm, body, out):
    for key in RETIRED_KEYS:
        fm.pop(key, None)
    fm["build"] = layout.split(build)[1]
    fm["format"] = str(model.FORMAT)
    fm["signed_off"] = [p for p in fm.get("signed_off", []) if p in model.PHASES]
    fm["signed_off_by"] = [e for e in fm.get("signed_off_by", [])
                           if e.split("=")[0] in model.PHASES]
    if fm.get("phase") not in model.PHASES:
        # publish is the version's now; a build that reached it was reviewed
        fm["phase"] = "4-review"
    if fm.get("status") not in model.STATUSES:
        fm["status"] = "signed-off" if fm["phase"] in fm["signed_off"] else "in-progress"
    if fm["phase"] in fm["signed_off"]:
        fm["status"] = "signed-off"
    fm["gate"] = model.GATES[fm["phase"]]
    if layout.is_finished(fm):
        fm["next"] = "build complete; another build in %s, or publish it" % layout.split(build)[0]
    state.touch(fm)
    path = layout.state_path(root, build)
    state.write(path, fm, body)
    out.say("updated %s (format %s)" % (layout.rel(root, path), model.FORMAT))
    review = layout.phase_path(root, build, "4-review")
    if os.path.exists(review):
        with open(review, encoding="utf-8") as fh:
            text = fh.read()
        renamed = text.replace("| Owed to publish |", "| Owed to go-live |")
        if renamed != text:
            with open(review, "w", encoding="utf-8") as fh:
                fh.write(renamed)
            out.say("updated %s: Owed to publish -> Owed to go-live" % layout.rel(root, review))


def _relink(root, path, out):
    """The folder moved one level down, so a link out of it needs one more ../ -- when that is
    what makes it resolve. A link that already resolves is left alone."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    here = os.path.dirname(path)

    def follow(match):
        target = match.group(1)
        bare = target.split("#")[0]
        if os.path.exists(os.path.normpath(os.path.join(here, bare))) or \
                not os.path.exists(os.path.normpath(os.path.join(here, "..", bare))):
            return match.group(0)
        return "](../%s)" % target

    moved = re.sub(r"\]\((\.\./[^)\s]*)\)", follow, text)
    if moved != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(moved)
        out.say("updated %s: links out of the folder follow it" % layout.rel(root, path))


def _flag(args, name):
    if name in args:
        i = args.index(name)
        if i + 1 < len(args):
            return args[i + 1]
    return None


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
