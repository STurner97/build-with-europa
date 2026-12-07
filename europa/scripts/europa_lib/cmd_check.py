"""check [build] -- the enforcement point. Every failure is named so it can be fixed.

Several checks are text matching, which is brittle. The price of mechanical checking is format
discipline in the documents: requirement rows start `| M1 |`, open questions are `O<n>`. That is
stated in the skills rather than discovered here.
"""

import datetime
import os
import re
import shutil
import subprocess

from . import layout, model, state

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

# Codes that mean "this phase is not finished yet", as opposed to "this is wrong". A phase in
# progress is SUPPOSED to fail these, so the Stop hook ignores them until the phase claims to be
# done. signoff always enforces every code.
GATE_ONLY = {"C7", "C8", "C9", "C10", "C16", "C17", "C19", "C20", "C21", "C22", "C23", "C24",
             "C25"}
# Codes true of this machine, not of the work: a teammate without the tool is not adrift. check
# and signoff report them; the Stop hook does not block on them.
MACHINE_ONLY = {"C26"}
EDIT_LOG_HEADING = re.compile(r"^#{2,4}\s+Edit log\b", re.I)
DATED_ENTRY = re.compile(r"^\s*[-*]\s+[*_]*\d{4}-\d{2}-\d{2}")
FINAL_ACCEPTANCE_HEADING = re.compile(r"^#{2,4}\s+Final acceptance\b", re.I)
REQUIREMENTS_MET_HEADING = re.compile(r"^#{2,4}\s+Requirements met\b", re.I)
# Install test was the heading when publishing meant a distributable; both still count.
DELIVERY_TEST_HEADING = re.compile(r"^#{2,4}\s+(Install|Delivery) test\b", re.I)
NOTHING_OWED = re.compile(r"^(no|none|nothing)$", re.I)
NEXT_STEPS_HEADING = re.compile(r"^#{2,4}\s+Next steps\b", re.I)

# A verdict that records a check not yet passed. Acceptance means a real result.
NOT_A_VERDICT = re.compile(r"^(|-|—|pending|not yet run|todo|tbd|\?)$", re.I)
ACCEPTANCE_HEADING = re.compile(r"^#{2,4}\s+Acceptance\b", re.I)

# How a build reaches its users, from the brief's delivery fact. distribute: a package people
# install. deploy: a service someone puts live. none: nothing to deliver yet.
DELIVERIES = ["distribute", "deploy", "none"]
MERGES = ["merge", "squash", "rebase"]
# A brief value the developer performs by hand, which no machine can resolve: "manual: ...".
MANUAL = re.compile(r"^`?manual\s*:", re.I)
COMMAND_FACTS = ("test", "build", "lint", "deploy", "publish")


def run(args, out):
    root = layout.repo_root()
    wanted = [a for a in args if not a.startswith("-")]
    builds = [wanted[0]] if wanted else layout.builds(root)
    if not builds:
        out.say("no builds to check")
        return 0

    failed = 0
    for build in builds:
        problems = validate(root, build)
        if problems:
            failed += 1
            out.fail("%s: %d problem%s" % (build, len(problems), "" if len(problems) == 1 else "s"))
            for code, message in problems:
                out.fail("  %s  %s" % (code, message))
        else:
            out.say("%s: ok" % build)
    return 1 if failed else 0


def bookkeeping_only(problems):
    """The subset that is wrong whatever phase the build is in."""
    return [(code, message) for code, message in problems if code not in GATE_ONLY]


def validate(root, build):
    """Every problem with one build, as (code, message)."""
    problems = []
    path = layout.state_path(root, build)
    if not os.path.exists(path):
        return [("C1", "no state file at %s" % os.path.relpath(path, root))]
    try:
        fm, body = state.read(path)
    except state.StateError as exc:
        return [("C1", "state file front matter: %s" % exc)]
    if model.has_iterations(fm):
        return _validate_nested(root, build, fm)

    problems += _front_matter(fm, build)
    problems += _dates(fm)
    problems += _signoff_consistency(fm)
    small = fm.get("size") == "small"
    if not small:
        problems += _documents_exist(root, build, fm)
        problems += _requirements(root, build, fm)
        problems += _agreed(root, build, fm)
        problems += _design(root, build, fm)
        problems += _planned_version(root, fm)
        problems += _acceptance(root, build, fm)
        problems += _edit_logs(root, build, fm)
        problems += _review(root, build, fm)
        problems += _requirements_met(root, build, fm)
        problems += _owed_to_publish(root, build, fm)
        problems += _publish(root, build, fm)
    problems += _questions(root, build, fm, body)
    problems += _no_todos(root, build, fm, small)
    problems += _tag(root, build, fm)
    problems += _accepted(root, fm)
    problems += _brief(root, fm)
    problems += _links(root, build)
    if fm.get("status") == "abandoned":
        # It will never finish, so it is never held to completeness; its record must still be
        # consistent and its links still resolve.
        return bookkeeping_only(problems)
    return problems


def _validate_nested(root, build, fm):
    """A build made of iterations. For now its state files are checked -- the build's and each
    iteration's -- along with its links and the brief; the checks of its documents follow as the
    phases that write them are built."""
    problems = _state_keys(fm, model.BUILD_REQUIRED_KEYS, model.BUILD_PHASES, "build", build,
                           "0-build.md")
    problems += _dates(fm)
    current = (fm.get("iteration") or "").strip()
    names = layout.iterations(root, build)
    if current and current not in names:
        problems.append(("C1", "iteration names %r, which is not an iteration folder of this "
                               "build" % current))
    for name in names:
        ipath = layout.iteration_state_path(root, build, name)
        where = "%s/0-iteration.md" % name
        if not os.path.exists(ipath):
            problems.append(("C1", "%s does not exist" % where))
            continue
        try:
            ifm, _ = state.read(ipath)
        except state.StateError as exc:
            problems.append(("C1", "%s front matter: %s" % (where, exc)))
            continue
        problems += _state_keys(ifm, model.ITERATION_REQUIRED_KEYS, model.ITERATION_PHASES,
                                "iteration", name, where)
        problems += [(code, "%s: %s" % (where, message)) for code, message in _dates(ifm)]
    problems += _brief(root, fm)
    problems += _links(root, build)
    if fm.get("status") == "abandoned":
        return bookkeeping_only(problems)
    return problems


def _state_keys(fm, required, phases, identity, name, where):
    """C1, C2 and C4 for a build's or an iteration's state file."""
    if not fm:
        return [("C1", "%s has no front matter; it must open with a --- fence" % where)]
    problems = []
    for key in required:
        if key not in fm:
            problems.append(("C1", "%s is missing %s" % (where, key)))
    if fm.get("phase") and fm["phase"] not in phases:
        problems.append(("C1", "%s: phase %r is not one of %s"
                         % (where, fm["phase"], ", ".join(phases))))
    if fm.get("status") and fm["status"] not in model.STATUSES:
        problems.append(("C1", "%s: status %r is not one of %s"
                         % (where, fm["status"], ", ".join(model.STATUSES))))
    if fm.get(identity) != name:
        problems.append(("C2", "%s: %s is %r but the folder is %r"
                         % (where, identity, fm.get(identity), name)))
    for key in ("gate", "next"):
        if not (fm.get(key) or "").strip():
            problems.append(("C4", "%s: %s is empty; a phase with no %s is how work stalls"
                             % (where, key, "exit condition" if key == "gate" else "next action")))
    return problems


def _front_matter(fm, build):
    problems = []
    if not fm:
        return [("C1", "no front matter; the state file must open with a --- fence")]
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
    if fm.get("size") and fm["size"] not in model.SIZES:
        problems.append(("C1", "size %r is not small or standard" % fm["size"]))
    if fm.get("build") != build:
        problems.append(("C2", "build is %r but the folder is %r" % (fm.get("build"), build)))
    for key in ("gate", "next"):
        if not (fm.get(key) or "").strip():
            problems.append(("C4", "%s is empty; a phase with no %s is how builds stall"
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
        if not os.path.exists(layout.phase_path(root, build, want)):
            problems.append(("C6", "%s.md does not exist" % want))
    return problems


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


def _requirements(root, build, fm):
    phase = fm.get("phase")
    if model.phase_index(phase) < 0:
        return []
    path = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(path):
        return []
    text = _read(path)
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
    if not wont:
        problems.append(("C8", "the Won't-have section is empty. Name what this build is NOT "
                               "doing and where it goes instead -- it is the only mechanical "
                               "resistance to scope creep in this workflow"))
    return problems


def _cells(line):
    """A table row's cells, stripped. The leading and trailing pipes make no cell."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _requirement_rows(text):
    """Every M, S and C row of a requirements document, as {id: cells}; the first row wins."""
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


def _agreed(root, build, fm):
    """C22 (format 2): every requirement says how it is accepted, and the developer agreed it.

    An agent's reading of a requirement is not the developer's. Nothing enters the scope without
    an explicit yes, except a fix to behaviour already agreed.
    """
    if _format(fm) < 2 or model.phase_index(fm.get("phase")) < 0:
        return []
    path = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(path):
        return []
    problems = []
    for rid, cells in _requirement_rows(_read(path)).items():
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
    phase = fm.get("phase")
    if model.phase_index(phase) < model.phase_index("2-design"):
        return []
    path = layout.phase_path(root, build, "2-design")
    if not os.path.exists(path):
        return []
    design = _read(path)
    problems = []

    req = layout.phase_path(root, build, "1-requirements")
    if os.path.exists(req):
        musts = [rid for rid, _ in _moscow(_read(req))[0]["M"]]
        missing = [m for m in musts if not re.search(r"\b%s\b" % re.escape(m), design)]
        if missing:
            problems.append(("C9", "design never mentions %s" % ", ".join(missing)))

    if not EVIDENCE.search(design):
        problems.append(("C10", "design holds no evidence block. Any claim about a system you do "
                                "not control must quote the command and output that prove it -- "
                                "use: europa evidence <command>"))
    return problems


def _planned_version(root, fm):
    """C23 (format 2): design chooses the version the build goes out in, or none.

    Decided at design, the number is stamped once, in development, instead of churning through
    every document when publish finally picks one.
    """
    if _format(fm) < 2 or model.phase_index(fm.get("phase")) < model.phase_index("2-design"):
        return []
    version = (fm.get("version") or "").strip()
    if not version:
        return [("C23", "no version planned: design records version: and stage: in the state "
                        "file, or version: none if this build publishes nothing")]
    # alpha, beta and full are stages of something people install; a deployed service has none
    staged = delivery(brief_facts(root)) != "deploy"
    if version != model.NO_VERSION and staged and not (fm.get("stage") or "").strip():
        return [("C23", "version %s has no stage (%s)" % (version, ", ".join(model.STAGES)))]
    return []


def _acceptance(root, build, fm):
    """C17: in code, every Must carries a real acceptance verdict.

    Acceptance is what the build is signed off against, so it is checked against the agreed list
    rather than against a general impression that the build works.
    """
    if model.phase_index(fm.get("phase")) < model.phase_index(model.ACCEPT_PHASE):
        return []
    dev = layout.phase_path(root, build, model.ACCEPT_PHASE)
    req = layout.phase_path(root, build, "1-requirements")
    if not (os.path.exists(dev) and os.path.exists(req)):
        return []
    musts = [rid for rid, _ in _moscow(_read(req))[0]["M"]]

    verdicts = {}
    inside = False
    for line in _read(dev).split("\n"):
        if ACCEPTANCE_HEADING.match(line):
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
            problems.append(("C17", "%s has no row in the acceptance table" % rid))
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


def _edit_logs(root, build, fm):
    """C19: every signed-off phase document, and the current one, has a dated edit log entry."""
    wanted = list(fm.get("signed_off", []))
    if fm.get("phase") in model.PHASES:
        wanted.append(fm["phase"])
    problems = []
    for phase in sorted(set(wanted), key=model.phase_index):
        path = layout.phase_path(root, build, phase)
        if not os.path.exists(path):
            continue
        lines = _section(_read(path), EDIT_LOG_HEADING)
        if lines is None:
            problems.append(("C19", "%s.md has no Edit log section" % phase))
        elif not any(DATED_ENTRY.match(l) for l in lines):
            problems.append(("C19", "%s.md has no dated entry in its Edit log "
                                    "(- **YYYY-MM-DD** what changed)" % phase))
    return problems


def _rows(lines):
    """Data rows of the first table in some lines: header and separator dropped."""
    rows = [l for l in lines if l.strip().startswith("|")]
    return [r for r in rows[2:] if r.strip()]


def _review(root, build, fm):
    """C20: review ends with a final acceptance test the developer passed, and next steps."""
    if model.phase_index(fm.get("phase")) < model.phase_index("4-review"):
        return []
    path = layout.phase_path(root, build, "4-review")
    if not os.path.exists(path):
        return []
    text = _read(path)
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
        problems.append(("C20", "4-review.md has no Next steps: say what the next build should be"))
    return problems


def _met_rows(root, build):
    """The review's Requirements met table, as {id: cells}."""
    path = layout.phase_path(root, build, "4-review")
    if not os.path.exists(path):
        return None
    lines = _section(_read(path), REQUIREMENTS_MET_HEADING)
    if lines is None:
        return None
    rows = {}
    for row in _rows(lines):
        match = ROW_ID.match(row)
        if match:
            rows[match.group(1)] = _cells(row)
    return rows


def _requirements_met(root, build, fm):
    """C24 (format 2): review states, requirement by requirement, whether the build meets it.

    A requirement whose proof was handed on and never paid is invisible without this table.
    """
    if _format(fm) < 2 or model.phase_index(fm.get("phase")) < model.phase_index("4-review"):
        return []
    req = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(req):
        return []
    met = _met_rows(root, build)
    if met is None:
        return [("C24", "4-review.md has no Requirements met table")]
    problems = []
    for rid in _requirement_rows(_read(req)):
        cells = met.get(rid)
        if cells is None:
            problems.append(("C24", "%s has no row in Requirements met" % rid))
        elif len(cells) < 4 or not _real(cells[3]):
            problems.append(("C24", "%s has no verdict for the build as reviewed" % rid))
    return problems


def _owed_to_publish(root, build, fm):
    """C25 (format 2): what review owes to publish is proven by the delivery test -- an install
    test for a distributable, a live check for a deployed service."""
    if _format(fm) < 2 or fm.get("phase") != "5-publish":
        return []
    met = _met_rows(root, build) or {}
    owed = [rid for rid, cells in met.items() if len(cells) > 4 and _real(cells[4])
            and not NOTHING_OWED.match(cells[4].strip())]
    if not owed:
        return []
    path = layout.phase_path(root, build, "5-publish")
    lines = _section(_read(path), DELIVERY_TEST_HEADING) if os.path.exists(path) else None
    rows = _rows(lines or [])
    test = "live check" if delivery(brief_facts(root)) == "deploy" else "install test"
    problems = []
    for rid in owed:
        proving = [r for r in rows if re.search(r"\b%s\b" % rid, r)]
        if not proving:
            problems.append(("C25", "review owes %s to publish, but the %s has no row for it"
                                    % (rid, test)))
        elif not any(_real(_cells(r)[-1]) for r in proving):
            problems.append(("C25", "%s's %s row has no result yet" % (rid, test)))
    return problems


def _publish(root, build, fm):
    """C21: a project that delivers records the version (or none), a distributable its stage too;
    a stage is a real one.

    Checked only until publish is signed off. After that the record is history, and a build that
    finished before the project could publish is not wrong for having no version.
    """
    problems = []
    stage = (fm.get("stage") or "").strip()
    version = (fm.get("version") or "").strip()
    if stage and stage not in model.STAGES:
        problems.append(("C21", "stage %r is not one of %s" % (stage, ", ".join(model.STAGES))))
    if fm.get("phase") != "5-publish" or "5-publish" in fm.get("signed_off", []):
        return problems
    if version == model.NO_VERSION:
        return problems
    how = delivery(brief_facts(root))
    if how != "none" and not version:
        problems.append(("C21", "the brief says this project delivers (%s) but no version is "
                                "recorded (or version: none, if this build publishes nothing)"
                                % how))
    if how == "distribute" and version and not stage:
        problems.append(("C21", "the brief records a publish command but no stage is recorded "
                                "(%s)" % ", ".join(model.STAGES)))
    if version and _tag_list(root, "v%s" % version):
        problems.append(("C21", "v%s is already tagged: a published version is never reused"
                                % version))
    return problems


def _tag_list(root, tag):
    """Whether a tag exists. A repository git cannot read has none."""
    try:
        return subprocess.run(["git", "-C", root, "tag", "--list", tag],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def _format(fm):
    """The template format a build was written to; a state file without the key is format 1."""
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


def _questions(root, build, fm, body):
    declared = state.open_questions(body)
    problems = []
    referenced = set()
    for path in _build_docs(root, build):
        referenced |= set(re.findall(r"\bO\d+\b", _read(path)))
    for ref in sorted(referenced - declared):
        problems.append(("C11", "%s is referenced but not in the state file's open questions" % ref))
    for ref in sorted(set(fm.get("blocked_on", [])) - declared):
        problems.append(("C11", "blocked_on names %s, which is not an open question" % ref))
    return problems


def _no_todos(root, build, fm, small):
    problems = []
    targets = [layout.state_path(root, build)] if small else [
        layout.phase_path(root, build, p) for p in fm.get("signed_off", [])]
    if small and fm.get("status") != "signed-off":
        return []
    for path in targets:
        if not os.path.exists(path):
            continue
        for number, line in enumerate(_read(path).split("\n"), 1):
            if TODO.search(line):
                problems.append(("C12", "%s:%d still says %s in a signed-off phase"
                                 % (os.path.basename(path), number, TODO.search(line).group(1))))
    return problems


def _tag(root, build, fm):
    complete = all(p in fm.get("signed_off", []) for p in model.PHASES)
    if not complete:
        return []
    tag = "build/%s" % build
    try:
        found = subprocess.run(["git", "-C", root, "tag", "--list", tag],
                               capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return [("C13", "cannot read git tags to confirm %s" % tag)]
    return [] if found else [("C13", "every phase is signed off but the tag %s does not exist" % tag)]


def _brief(root, fm=None):
    path = layout.brief_path(root)
    if not os.path.exists(path):
        return [("C14", "no project brief at docs/project.md. europa cannot learn this "
                        "project's commands -- run: europa-docs project")]
    problems = []
    facts = _facts(_read(path))
    phase = (fm or {}).get("phase", "")
    building = model.phase_index(phase) >= model.phase_index(model.ACCEPT_PHASE)
    if building and _blank(facts.get("test", "")):
        problems.append(("C16", "coding has started but the brief records no test "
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


def _links(root, build):
    problems = []
    for path in _build_docs(root, build):
        here = os.path.dirname(path)
        for target in LINK.findall(_strip_code(_read(path))):
            target = target.split("#")[0].strip()
            if not target or re.match(r"^[a-z]+:", target):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(here, target))):
                problems.append(("C15", "%s links to %s, which does not exist"
                                 % (os.path.relpath(path, layout.build_dir(root, build)), target)))
    return problems


def brief_facts(root):
    """The brief's facts, or none when there is no brief."""
    path = layout.brief_path(root)
    return _facts(_read(path)) if os.path.exists(path) else {}


def delivery(facts):
    """distribute, deploy or none. Unstated, a project with a publish fact distributes, as every
    project did before delivery was a fact."""
    value = facts.get("delivery", "").strip().lower()
    if value in DELIVERIES:
        return value
    return "none" if _blank(facts.get("publish", "")) else "distribute"


def is_manual(value):
    return bool(MANUAL.match(value.strip()))


def gate(root, me):
    """What the Stop hook blocks on: (build, code, message) across the builds this developer
    owns. A teammate's merged-in build is its owner's to finish, and is left to their sessions;
    a build with no owner predates owners and is everyone's."""
    blocking = []
    for build in layout.builds(root):
        try:
            fm, _ = state.read(layout.state_path(root, build))
        except (OSError, state.StateError):
            continue
        owner = fm.get("owner", "")
        if owner and me and owner != me:
            continue
        # an abandoned build is still checked, but validate holds it to bookkeeping only
        if fm.get("status") == "signed-off" and model.finished(fm):
            continue
        problems = [(c, m) for c, m in validate(root, build) if c not in MACHINE_ONLY]
        if fm.get("status") in ("in-progress", "blocked"):
            # mid-phase: an unfinished document is not a gate crossed
            problems = bookkeeping_only(problems)
        blocking += [(build, code, message) for code, message in problems]
    return blocking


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
    """Every markdown document in a build, its iterations' included."""
    folder = layout.build_dir(root, build)
    if not os.path.isdir(folder):
        return []
    found = [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if n.endswith(".md")]
    for name in layout.iterations(root, build):
        sub = layout.iteration_dir(root, build, name)
        found += [os.path.join(sub, n) for n in sorted(os.listdir(sub)) if n.endswith(".md")]
    return found


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return state.strip_comments(fh.read())
