"""check [build | version] -- the enforcement point. Every failure is named so it can be fixed.

Several checks are text matching, which is brittle. The price of mechanical checking is format
discipline in the documents: requirement rows start `| M1 |`, open questions are `O<n>`. That is
stated in the skills rather than discovered here.

A clean check on something awaiting sign-off prints the sign-off banner: the gate is the
developer's, and it should look like it.
"""

import datetime
import os
import re
import shutil
import subprocess

from . import gates, gitread, layout, model, state, versions

MOSCOW_HEADINGS = [
    (re.compile(r"^#{2,4}\s+Must\s+have", re.I), "M"),
    (re.compile(r"^#{2,4}\s+Should\s+have", re.I), "S"),
    (re.compile(r"^#{2,4}\s+Could\s+have", re.I), "C"),
    (re.compile(r"^#{2,4}\s+Won'?t\s+have", re.I), "W"),
]
ROW_ID = re.compile(r"^\|\s*([MSCW]\d+)\s*\|\s*([^|]*?)\s*\|")
ANY_ROW = re.compile(r"^\|\s*(?![-: ]+\|)([^|]+?)\s*\|")
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
TODO = re.compile(r"\b(TODO|TBD)\b")
EVIDENCE = re.compile(r"^```console\s*$", re.M)

# Codes that mean "this step is not finished yet", as opposed to "this is wrong". A step in
# progress is SUPPOSED to fail these, so the Stop hook ignores them until the step claims to be
# done. signoff always enforces every code.
GATE_ONLY = {"C7", "C8", "C9", "C10", "C16", "C17", "C19", "C20", "C22", "C24", "C25", "C28",
             "C29", "C30", "C32"}
# Codes true of this machine, not of the work: a teammate without the tool, or with older
# skills, is not adrift. check and signoff report them; the Stop hook does not block on them.
MACHINE_ONLY = {"C26", "C33"}
EDIT_LOG_HEADING = re.compile(r"^#{2,4}\s+Edit log\b", re.I)
DATED_ENTRY = re.compile(r"^\s*[-*]\s+[*_]*\d{4}-\d{2}-\d{2}")
FINAL_ACCEPTANCE_HEADING = re.compile(r"^#{2,4}\s+Final acceptance\b", re.I)
REQUIREMENTS_MET_HEADING = re.compile(r"^#{2,4}\s+Requirements met\b", re.I)
NEXT_STEPS_HEADING = re.compile(r"^#{2,4}\s+Next steps\b", re.I)

# A verdict that records a check not yet passed. Acceptance means a real result.
NOT_A_VERDICT = re.compile(r"^(|-|—|pending|not yet run|todo|tbd|\?)$", re.I)
UAT_HEADING = re.compile(r"^#{2,4}\s+(User acceptance testing|Acceptance)\b", re.I)

DELIVERIES = ["distribute", "deploy", "none"]
MERGES = ["merge", "squash", "rebase"]
# A brief value the developer performs by hand, which no machine can resolve: "manual: ...".
MANUAL = re.compile(r"^`?manual\s*:", re.I)
COMMAND_FACTS = ("test", "build", "lint", "deploy", "publish")


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    if wanted:
        targets = [wanted[0]]
    else:
        targets = []
        for version in layout.versions(root):
            targets.append(version)
            targets += layout.builds_in(root, version)
    if not targets:
        out.say("no versions to check")
        return 0

    failed, ready = 0, []
    for target in targets:
        problems = validate_any(root, target)
        if problems:
            failed += 1
            out.fail("%s: %d problem%s" % (target, len(problems), "" if len(problems) == 1 else "s"))
            for code, message in problems:
                out.fail("  %s  %s" % (code, message))
        else:
            out.say("%s: ok" % target)
            waiting = awaiting(root, target)
            if waiting:
                ready.append((target, waiting))
    for target, step in ready:
        gates.needed(out, target, step)
    return 1 if failed else 0


def validate_any(root, target):
    return validate(root, target) if "/" in target else validate_version(root, target)


def awaiting(root, target):
    """The gate a build or version is waiting at, or empty."""
    try:
        if "/" in target:
            fm, _ = state.read(layout.state_path(root, target))
            return fm.get("phase") if fm.get("status") == "awaiting-signoff" else ""
        fm, _ = state.read(layout.version_path(root, target))
    except (OSError, state.StateError):
        return ""
    return gate_of(fm) if fm.get("status") == "awaiting-signoff" else ""


def gate_of(fm):
    """The version gate its step leads to: publish, live, or a small version's single one."""
    if "publish" in fm.get("signed_off", []):
        return "live"
    if fm.get("type") == "small":
        return "small"
    return "publish" if fm.get("step") == "publish" else ""


def bookkeeping_only(problems):
    """The subset that is wrong whatever step the work is in."""
    return [(code, message) for code, message in problems if code not in GATE_ONLY]


# ======================================================================== builds

def validate(root, build):
    """Every problem with one build, as (code, message)."""
    path = layout.state_path(root, build)
    if not os.path.exists(path):
        return [("C1", "no state file at %s" % layout.rel(root, path))]
    try:
        fm, body = state.read(path)
    except state.StateError as exc:
        return [("C1", "state file front matter: %s" % exc)]
    newer = _newer(fm)
    if newer:
        return newer

    problems = []
    problems += _front_matter(fm, build)
    problems += _dates(fm)
    problems += _signoff_consistency(fm)
    problems += _documents_exist(root, build, fm)
    problems += _requirements(_doc(root, build, "1-requirements"), fm, 0)
    problems += _agreed(_doc(root, build, "1-requirements"), fm, 0)
    problems += _design(root, build, fm)
    problems += _uat(_doc(root, build, "1-requirements"), _doc(root, build, model.UAT_PHASE),
                     fm, model.phase_index(model.UAT_PHASE))
    problems += _edit_logs(root, build, fm)
    problems += _review(root, build, fm)
    problems += _requirements_met(root, build, fm)
    problems += _questions(_build_docs(root, build), fm, body)
    problems += _no_todos(root, build, fm)
    problems += _accepted(root, fm)
    problems += _brief(root, fm)
    problems += _links(_build_docs(root, build))
    if fm.get("status") == "abandoned":
        # It will never finish, so it is never held to completeness; its record must still be
        # consistent and its links still resolve.
        return bookkeeping_only(problems)
    return problems


def _newer(fm):
    """C33: written by skills newer than these. Left alone rather than misjudged."""
    if _format(fm) > model.FORMAT:
        return [("C33", "written to format %s, newer than these skills know (%s): update your "
                        "skills (git pull in ~/.claude/skills)" % (fm.get("format"), model.FORMAT))]
    return []


def _front_matter(fm, build):
    problems = []
    if not fm:
        return [("C1", "no front matter; the state file must open with a --- fence")]
    if _format(fm) < model.FORMAT:
        problems.append(("C1", "written to format %s; move it to version-first with: pipeline "
                               "format --upgrade" % (fm.get("format") or "1")))
    for key in model.REQUIRED_KEYS:
        if key not in fm:
            problems.append(("C1", "front matter is missing %s" % key))
    if fm.get("phase") in model.RETIRED:
        problems.append(("C1", "phase %r is a retired name; it is now %s (see "
                               "reference/migration.md)" % (fm["phase"], model.RETIRED[fm["phase"]])))
    elif fm.get("phase") and fm["phase"] not in model.PHASES:
        problems.append(("C1", "phase %r is not one of %s" % (fm["phase"], ", ".join(model.PHASES))))
    if fm.get("status") and fm["status"] not in model.STATUSES:
        problems.append(("C1", "status %r is not one of %s" % (fm["status"], ", ".join(model.STATUSES))))
    if fm.get("build") != layout.split(build)[1]:
        problems.append(("C2", "build is %r but the folder is %r"
                               % (fm.get("build"), layout.split(build)[1])))
    for key in ("gate", "next"):
        if not (fm.get(key) or "").strip():
            problems.append(("C4", "%s is empty; a step with no %s is how work stalls"
                             % (key, "exit condition" if key == "gate" else "next action")))
    return problems


def _dates(fm):
    raw = fm.get("updated", "")
    try:
        when = datetime.date.fromisoformat(raw)
    except ValueError:
        return [("C3", "updated %r is not a YYYY-MM-DD date" % raw)]
    if when > datetime.date.today():
        return [("C3", "updated %s is in the future" % raw)]
    return []


def _signoff_consistency(fm):
    phase = fm.get("phase")
    if phase not in model.PHASES:
        return []
    signed = fm.get("signed_off", [])
    forced = fm.get("forced", [])
    problems = []
    for bad in [p for p in signed if p not in model.PHASES]:
        problems.append(("C5", "signed_off names %r, which is not a phase" % bad))
    missing = [p for p in model.phases_before(phase) if p not in signed]
    if missing and phase not in forced:
        problems.append(("C5", "in %s but %s never signed off" % (phase, ", ".join(missing))))
    if fm.get("status") == "signed-off" and phase not in signed:
        problems.append(("C5", "status is signed-off but %s is not in signed_off" % phase))
    return problems


def _documents_exist(root, build, fm):
    phase = fm.get("phase")
    wanted = list(fm.get("signed_off", []))
    if phase in model.PHASES:
        wanted.append(phase)
    problems = []
    for want in sorted(set(wanted), key=model.phase_index):
        if want in model.PHASES and not os.path.exists(layout.phase_path(root, build, want)):
            problems.append(("C6", "%s.md does not exist" % want))
    return problems


def _doc(root, build, phase):
    path = layout.phase_path(root, build, phase)
    return _read(path) if os.path.exists(path) else None


def _moscow(text):
    """Requirement ids by MoSCoW section, plus any id found outside one."""
    sections = {letter: [] for _, letter in MOSCOW_HEADINGS}
    rows_in_section = {letter: 0 for _, letter in MOSCOW_HEADINGS}
    current = None
    stray = []
    for line in text.split("\n"):
        heading = None
        for pattern, letter in MOSCOW_HEADINGS:
            if pattern.match(line):
                heading = letter
                break
        if heading:
            current = heading
            continue
        if line.startswith("#"):
            current = None
        match = ROW_ID.match(line)
        if match:
            if current:
                sections[current].append((match.group(1), match.group(2)))
            else:
                stray.append(match.group(1))
        elif current and ANY_ROW.match(line):
            label = ANY_ROW.match(line).group(1).strip()
            if label and label.lower() not in ("#", "requirement", "deferred"):
                rows_in_section[current] += 1
    return sections, stray, rows_in_section


def _requirements(text, fm, from_index, need_wont=True):
    """C7, C8: the MoSCoW list is well formed, has a Must, and names what it is not doing."""
    if text is None or model.phase_index(fm.get("phase")) < from_index:
        return []
    sections, stray, extra_rows = _moscow(text)
    problems = []
    seen = {}
    for letter, ids in sections.items():
        for rid, text_of in ids:
            if not rid.startswith(letter):
                problems.append(("C7", "%s sits in the %s-have section" % (rid, letter)))
            if rid in seen:
                problems.append(("C7", "%s is used twice" % rid))
            if not text_of.strip():
                problems.append(("C7", "%s has no requirement text" % rid))
            seen[rid] = True
    for rid in stray:
        problems.append(("C7", "%s has no MoSCoW section, so it has no priority" % rid))
    if not sections["M"]:
        problems.append(("C7", "no Must requirements; requirements are not done"))

    wont = len(sections["W"]) + extra_rows["W"]
    if need_wont and not wont:
        problems.append(("C8", "the Won't-have section is empty. Name what this build is NOT "
                               "doing and where it goes instead -- it is the only mechanical "
                               "resistance to scope creep in this workflow"))
    return problems


def _cells(line):
    """A table row's cells, stripped. The leading and trailing pipes make no cell."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _requirement_rows(text):
    """Every M, S and C row of a requirements list, as {id: cells}; the first row wins."""
    sections = _moscow(text)[0]
    wanted = {rid for letter in "MSC" for rid, _ in sections[letter]}
    rows = {}
    for line in text.split("\n"):
        match = ROW_ID.match(line)
        if match and match.group(1) in wanted and match.group(1) not in rows:
            rows[match.group(1)] = _cells(line)
    return rows


def _real(cell):
    """A cell that records something done, not a placeholder."""
    return not NOT_A_VERDICT.match(re.sub(r"[*_`]", "", cell).strip())


def _agreed(text, fm, from_index):
    """C22: every requirement says how it is accepted, and the developer agreed it.

    An agent's reading of a requirement is not the developer's. Nothing enters the scope without
    an explicit yes, except a fix to behaviour already agreed.
    """
    if text is None or model.phase_index(fm.get("phase")) < from_index:
        return []
    problems = []
    for rid, cells in _requirement_rows(text).items():
        if len(cells) < 4:
            problems.append(("C22", "%s has no Accepted by and Agreed columns" % rid))
            continue
        if not _real(cells[2]):
            problems.append(("C22", "%s does not say how it will be accepted" % rid))
        agreed = re.sub(r"[*_`]", "", cells[3]).strip().lower()
        if not _real(cells[3]) or agreed == "proposed":
            problems.append(("C22", "%s is not agreed by the developer yet (Agreed: %s)"
                                    % (rid, cells[3] or "blank")))
    return problems


def _design(root, build, fm):
    if model.phase_index(fm.get("phase")) < model.phase_index("2-design"):
        return []
    design = _doc(root, build, "2-design")
    if design is None:
        return []
    problems = []
    req = _doc(root, build, "1-requirements")
    if req is not None:
        musts = [rid for rid, _ in _moscow(req)[0]["M"]]
        missing = [m for m in musts if not re.search(r"\b%s\b" % re.escape(m), design)]
        if missing:
            problems.append(("C9", "design never mentions %s" % ", ".join(missing)))
    if not EVIDENCE.search(design):
        problems.append(("C10", "design holds no evidence block. Any claim about a system you do "
                                "not control must quote the command and output that prove it -- "
                                "use: pipeline evidence <command>"))
    return problems


def _uat(requirements, development, fm, from_index):
    """C17: every Must carries a real user acceptance verdict.

    Acceptance is what the build is signed off against, so it is checked against the agreed list
    rather than against a general impression that the build works.
    """
    if model.phase_index(fm.get("phase")) < from_index or requirements is None \
            or development is None:
        return []
    musts = [rid for rid, _ in _moscow(requirements)[0]["M"]]
    verdicts = {}
    inside = False
    for line in development.split("\n"):
        if UAT_HEADING.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):
            break
        match = ROW_ID.match(line) if inside else None
        if match:
            cells = _cells(line)
            verdicts[match.group(1)] = cells[-1] if len(cells) > 1 else ""
    problems = []
    for rid in musts:
        verdict = verdicts.get(rid)
        if verdict is None:
            problems.append(("C17", "%s has no row in the user acceptance testing table" % rid))
        elif not _real(verdict):
            problems.append(("C17", "%s has no acceptance verdict yet (%r)" % (rid, verdict)))
    return problems


def _section(text, heading):
    """The lines under a heading, up to the next heading of any level."""
    lines, inside = [], False
    for line in text.split("\n"):
        if heading.match(line):
            inside = True
            continue
        if inside and line.startswith("#"):
            break
        if inside:
            lines.append(line)
    return lines if inside else None


def _chapter(text, title):
    """A level-2 section with its subsections, up to the next level-2 heading."""
    lines, inside = [], False
    for line in text.split("\n"):
        if re.match(r"^##\s+%s\b" % re.escape(title), line, re.I):
            inside = True
            continue
        if inside and re.match(r"^##\s", line):
            break
        if inside:
            lines.append(line)
    return "\n".join(lines)


def _edit_log(name, text):
    lines = _section(text, EDIT_LOG_HEADING)
    if lines is None:
        return [("C19", "%s has no Edit log section" % name)]
    if not any(DATED_ENTRY.match(l) for l in lines):
        return [("C19", "%s has no dated entry in its Edit log (- **YYYY-MM-DD** what changed)"
                        % name)]
    return []


def _edit_logs(root, build, fm):
    """C19: every signed-off phase document, and the current one, has a dated edit log entry."""
    wanted = list(fm.get("signed_off", []))
    if fm.get("phase") in model.PHASES:
        wanted.append(fm["phase"])
    problems = []
    for phase in sorted(set(p for p in wanted if p in model.PHASES), key=model.phase_index):
        text = _doc(root, build, phase)
        if text is not None:
            problems += _edit_log("%s.md" % phase, text)
    return problems


def _rows(lines):
    """Data rows of the first table in some lines: header and separator dropped."""
    rows = [l for l in lines if l.strip().startswith("|")]
    return [r for r in rows[2:] if r.strip()]


def _review(root, build, fm):
    """C20: review ends with a final acceptance test the developer passed, and next steps."""
    if model.phase_index(fm.get("phase")) < model.phase_index("4-review"):
        return []
    text = _doc(root, build, "4-review")
    if text is None:
        return []
    problems = []
    lines = _section(text, FINAL_ACCEPTANCE_HEADING)
    rows = _rows(lines) if lines is not None else []
    if not rows:
        problems.append(("C20", "4-review.md has no final acceptance test recorded"))
    for row in rows:
        if not _real(_cells(row)[-1]):
            problems.append(("C20", "final acceptance row has no verdict yet: %s" % row.strip()[:60]))
    steps = _section(text, NEXT_STEPS_HEADING)
    if not steps or not "".join(steps).strip():
        problems.append(("C20", "4-review.md has no Next steps: another build, or publish"))
    return problems


def _met_rows(text):
    """The review's Requirements met table, as {id: cells}."""
    lines = _section(text, REQUIREMENTS_MET_HEADING)
    if lines is None:
        return None
    rows = {}
    for row in _rows(lines):
        match = ROW_ID.match(row)
        if match:
            rows[match.group(1)] = _cells(row)
    return rows


def _requirements_met(root, build, fm):
    """C24: review states, requirement by requirement, whether the build meets it.

    A requirement whose proof was handed on and never paid is invisible without this table.
    """
    if model.phase_index(fm.get("phase")) < model.phase_index("4-review"):
        return []
    req, review = _doc(root, build, "1-requirements"), _doc(root, build, "4-review")
    if req is None or review is None:
        return []
    met = _met_rows(review)
    if met is None:
        return [("C24", "4-review.md has no Requirements met table")]
    problems = []
    for rid in _requirement_rows(req):
        cells = met.get(rid)
        if cells is None:
            problems.append(("C24", "%s has no row in Requirements met" % rid))
        elif len(cells) < 4 or not _real(cells[3]):
            problems.append(("C24", "%s has no verdict for the build as reviewed" % rid))
    return problems


def _format(fm):
    """The template format a document was written to; one without the key is format 1."""
    try:
        return int(fm.get("format") or 1)
    except ValueError:
        return 1


def _accepted(root, fm):
    """C18: a recorded accepted commit exists. Bookkeeping, so the hook enforces it."""
    accepted = (fm.get("accepted") or "").strip()
    if not accepted:
        if model.ACCEPT_PHASE in fm.get("signed_off", []) and "accepted" in fm:
            return [("C18", "%s is signed off but accepted is empty" % model.ACCEPT_PHASE)]
        return []
    found = subprocess.run(["git", "-C", root, "cat-file", "-e", "%s^{commit}" % accepted],
                           capture_output=True, text=True)
    if found.returncode != 0:
        # a squash or rebase merge replaces the branch's commits by design; the accepted code
        # lives on in the commit that merged it
        if brief_facts(root).get("merge", "").strip().lower() in ("squash", "rebase"):
            return []
        return [("C18", "accepted %s is not a commit in this repository" % accepted)]
    return []


def _questions(paths, fm, body):
    declared = state.open_questions(body)
    problems = []
    referenced = set()
    for path in paths:
        referenced |= set(re.findall(r"\bO\d+\b", _read(path)))
    for ref in sorted(referenced - declared):
        problems.append(("C11", "%s is referenced but not in the open questions" % ref))
    for ref in sorted(set(fm.get("blocked_on", [])) - declared):
        problems.append(("C11", "blocked_on names %s, which is not an open question" % ref))
    return problems


def _no_todos(root, build, fm):
    problems = []
    for phase in fm.get("signed_off", []):
        path = layout.phase_path(root, build, phase)
        if not os.path.exists(path):
            continue
        problems += _todos(path)
    return problems


def _todos(path):
    problems = []
    for number, line in enumerate(_read(path).split("\n"), 1):
        if TODO.search(line):
            problems.append(("C12", "%s:%d still says %s in a signed-off document"
                             % (os.path.basename(path), number, TODO.search(line).group(1))))
    return problems


def _brief(root, fm=None):
    path = layout.brief_path(root)
    if not os.path.exists(path):
        return [("C14", "no project brief at docs/project.md. pipeline cannot learn this "
                        "project's commands -- run: pipeline-docs project")]
    problems = []
    facts = _facts(_read(path))
    phase = (fm or {}).get("phase", "")
    building = model.phase_index(phase) >= model.phase_index(model.UAT_PHASE)
    if building and _blank(facts.get("test", "")):
        problems.append(("C16", "development has started but the brief records no test "
                                "command. Testable code is the point; record how to run it"))
    for fact, allowed in (("delivery", DELIVERIES), ("merge", MERGES)):
        value = facts.get(fact, "").strip().lower()
        if value and not _blank(value) and value not in allowed:
            problems.append(("C14", "the brief records %s as %r; it is one of %s"
                             % (fact, value, ", ".join(allowed))))
    for fact, value in facts.items():
        if fact not in COMMAND_FACTS or _blank(value) or is_manual(value):
            continue
        command = _first_token(value)
        if not command:
            continue
        local = os.path.join(root, command)
        if not (os.path.exists(local) or shutil.which(command)):
            problems.append(("C26", "the brief records %s as %r but %s is not on this machine "
                                    "(a step done by hand is recorded as manual: ...)"
                             % (fact, value, command)))
    return problems


def _strip_code(text):
    """Fenced blocks and inline spans are examples, not links. Checking them is a false alarm."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def _links(paths):
    problems = []
    for path in paths:
        here = os.path.dirname(path)
        for target in LINK.findall(_strip_code(_read(path))):
            target = target.split("#")[0].strip()
            if not target or re.match(r"^[a-z]+:", target):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(here, target))):
                problems.append(("C15", "%s links to %s, which does not exist"
                                 % (os.path.basename(path), target)))
    return problems


# ======================================================================== versions

def validate_version(root, version):
    """Every problem with one version, as (code, message). What the step owes is checked only
    once the version reaches it; the hook leaves those codes alone until it claims to be done."""
    path = layout.version_path(root, version)
    if not os.path.exists(path):
        return [("C1", "no version document at %s" % layout.rel(root, path))]
    try:
        fm, body = state.read(path)
    except state.StateError as exc:
        return [("C1", "version document front matter: %s" % exc)]
    newer = _newer(fm)
    if newer:
        return newer

    problems = _version_front_matter(fm, version)
    problems += _dates(fm)
    problems += _one_per_branch(root, version, fm)
    problems += _questions([path], fm, body)
    problems += _links([path])
    problems += _brief(root)
    problems += _version_tag(root, version, fm)
    if fm.get("status") == "abandoned":
        return bookkeeping_only(problems)

    gate = gate_of(fm)
    if gate in ("publish", "small"):
        problems += publish_problems(root, version, fm)
    elif gate == "live" and fm.get("status") == "awaiting-signoff":
        problems += live_problems(root, version, fm)
    return problems


def _version_front_matter(fm, version):
    problems = []
    if not fm:
        return [("C1", "no front matter; version.md must open with a --- fence")]
    if _format(fm) < model.FORMAT:
        problems.append(("C1", "written to format %s; run: pipeline format --upgrade"
                               % (fm.get("format") or "1")))
    for key in model.VERSION_REQUIRED_KEYS:
        if key not in fm:
            problems.append(("C1", "front matter is missing %s" % key))
    for key, allowed in (("type", model.VERSION_TYPES), ("step", model.VERSION_STEPS),
                         ("status", model.STATUSES)):
        if fm.get(key) and fm[key] not in allowed:
            problems.append(("C1", "%s %r is not one of %s" % (key, fm[key], ", ".join(allowed))))
    for bad in [s for s in fm.get("signed_off", []) if s not in ("publish", "live")]:
        problems.append(("C5", "signed_off names %r; a version signs off publish and live" % bad))
    if "live" in fm.get("signed_off", []) and "publish" not in fm.get("signed_off", []):
        problems.append(("C5", "live is signed off but publish never was"))
    if fm.get("version") != version:
        problems.append(("C2", "version is %r but the folder is %r" % (fm.get("version"), version)))
    for key in ("gate", "next"):
        if not (fm.get(key) or "").strip():
            problems.append(("C4", "%s is empty; a step with no %s is how work stalls"
                             % (key, "exit condition" if key == "gate" else "next action")))
    return problems


def _one_per_branch(root, version, fm):
    """C27: a branch holds one version in progress. Two would merge into each other's go-live."""
    if not layout.in_progress(fm):
        return []
    others = [v for v in layout.open_versions(root, fm.get("branch")) if v != version]
    if others:
        return [("C27", "branch %s has %s in progress as well; a branch holds one version in "
                        "progress at a time" % (fm.get("branch"), ", ".join(others)))]
    return []


def _version_tag(root, version, fm):
    """C13: a version signed off as live carries its tag."""
    if "live" not in fm.get("signed_off", []):
        return []
    return [] if gitread.resolve(root, "refs/tags/v%s" % version) else [
        ("C13", "version %s is signed off as live but the tag v%s does not exist"
                % (version, version))]


def publish_problems(root, version, fm, commit=None):
    """What approving a version for go-live needs, checked against the commit that would go live
    (HEAD unless named): its builds reviewed and committed, its scope closed, its document
    written, every owed live check listed, nothing unannounced in the commit, and no earlier
    version on the branch still waiting to go live."""
    path = layout.version_path(root, version)
    document = _read(path)
    commit = commit or gitread.resolve(root, "HEAD")
    short = commit[:7] if commit else "HEAD"
    at_versions, at_builds = gitread.tree_at(root, commit) if commit else ({}, {})
    builds = layout.states(root)
    problems = []
    if fm.get("type") == "small":
        # a small version keeps its requirements in one section of its own document
        reqs = _chapter(document, "Requirements")
        problems += _requirements(reqs, {"phase": "4-review"}, 0, need_wont=False)
        problems += _agreed(reqs, {"phase": "4-review"}, 0)
        problems += _uat(reqs, document, {"phase": "4-review"}, 0)
    else:
        problems += versions.ready(version, builds, at_builds, short)
        problems += versions.scope_open(document)
        owed = []
        for build in versions.members(builds, version):
            review = _doc(root, build, "4-review")
            if review is not None:
                owed += versions.owed(build, review)
        problems += versions.live_checks(owed, document, need_results=False)
    problems += versions.written(document)
    problems += _todos(path)
    problems += versions.strays(version, at_builds, document, short)
    problems += versions.earlier_not_live(version, fm.get("branch"), at_versions,
                                          _tagged(root, at_versions))
    return problems


def live_problems(root, version, fm):
    """What signing a version off as live needs: its approval merged into the main branch, nothing
    unannounced came with it, every live check has a result, and what went live is recorded."""
    from . import cmd_version
    document = _read(layout.version_path(root, version))
    problems = []
    target = cmd_version.merge_target(root, version, fm)
    main = main_branch(root)
    if not target:
        problems.append(("C28", "the approval of %s is not committed yet: commit version.md, "
                                "then merge that commit" % version))
    elif not main or not gitread.went_live_at(root, target, main):
        problems.append(("C28", "%s is not in %s yet: merge it (git merge %s), and pull so the "
                                "local %s is current" % (target[:12], main or "the main branch",
                                                         target[:12], main or "branch")))
    elif main:
        tip = gitread.resolve(root, main)
        problems += versions.strays(version, gitread.builds_at(root, tip), document, tip[:7])
    owed = []
    for build in versions.members(layout.states(root), version):
        review = _doc(root, build, "4-review")
        if review is not None:
            owed += versions.owed(build, review)
    problems += versions.live_checks(owed, document, need_results=True)
    problems += versions.delivered(document)
    return problems


def _tagged(root, found):
    return {name for name in found if gitread.resolve(root, "refs/tags/v%s" % name)}


def main_branch(root):
    """The brief's main branch, if it records one."""
    main = brief_facts(root).get("main", "").strip()
    return "" if _blank(main) else main


# ======================================================================== the hook

def gate(root, me):
    """What the Stop hook blocks on: (target, code, message) across the work this developer owns.
    A teammate's work is its owner's to finish and is left to their sessions; work with no owner
    predates owners and is everyone's. Machine-only codes never block."""
    blocking = []
    for target, fm in _owned(root, me):
        problems = [(c, m) for c, m in validate_any(root, target) if c not in MACHINE_ONLY]
        if fm.get("status") in ("in-progress", "blocked") or (
                "/" not in target and not gate_of(fm)):
            # mid-step: an unfinished document is not a gate crossed
            problems = bookkeeping_only(problems)
        blocking += [(target, code, message) for code, message in problems]
    return blocking


def waiting_for_signoff(root, me):
    """[(target, step)] this developer's work awaiting their sign-off, for the hook's reminder."""
    return [(t, awaiting(root, t)) for t, fm in _owned(root, me)
            if fm.get("status") == "awaiting-signoff" and awaiting(root, t)]


def _owned(root, me):
    for version, vfm in layout.version_states(root).items():
        if _format(vfm) > model.FORMAT or "live" in vfm.get("signed_off", []):
            continue
        if _mine(vfm, me):
            yield version, vfm
        for build in layout.builds_in(root, version):
            try:
                fm, _ = state.read(layout.state_path(root, build))
            except (OSError, state.StateError):
                continue
            if _format(fm) > model.FORMAT or not _mine(fm, me):
                continue
            if layout.is_finished(fm) and fm.get("status") == "signed-off":
                continue
            yield build, fm


def _mine(fm, me):
    owner = fm.get("owner", "")
    return not (owner and me and owner != me)


# ======================================================================== the brief

def brief_facts(root):
    """The brief's facts, or none when there is no brief."""
    path = layout.brief_path(root)
    return _facts(_read(path)) if os.path.exists(path) else {}


def delivery(facts):
    """distribute, deploy or none. Unstated, a project with a publish fact distributes."""
    value = facts.get("delivery", "").strip().lower()
    if value in DELIVERIES:
        return value
    return "none" if _blank(facts.get("publish", "")) else "distribute"


def is_manual(value):
    return bool(MANUAL.match(value.strip()))


def _facts(text):
    """The brief's fact table. Prose for people, this row shape for the dispatcher."""
    facts = {}
    for line in text.split("\n"):
        match = re.match(r"^\|\s*([a-z][a-z ]*?)\s*\|\s*(.*?)\s*\|\s*$", line)
        if match and match.group(1) not in ("fact",):
            facts[match.group(1)] = match.group(2)
    return facts


def _blank(value):
    return value.strip() in ("", "-", "—", "n/a", "none")


def _first_token(value):
    value = re.sub(r"`", "", value).strip()
    return value.split()[0] if value else ""


def _build_docs(root, build):
    folder = layout.build_dir(root, build)
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if n.endswith(".md")]


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return state.strip_comments(fh.read())
