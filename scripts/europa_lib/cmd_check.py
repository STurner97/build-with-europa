"""check [build] -- the enforcement point. Every failure is named so it can be fixed.

Several checks are text matching, which is brittle. The price of mechanical checking is format
discipline in the documents: requirement rows start `| M1 |`, open questions are `O<n>`. That is
stated in the europa skill rather than discovered here.
"""

import datetime
import json
import os
import re
import shutil
import subprocess

from . import build_id, cmd_resolve, docs, gitread, layout, model, nested, state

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
GATE_ONLY = {"C7", "C8", "C9", "C10", "C16", "C17", "C19", "C20", "C22", "C24", "C25", "C27",
             "C31"}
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
ISSUES_HEADING = re.compile(r"^#{2,4}\s+Issues found", re.I)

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
    markers = [("C32", "%s still has merge conflict markers; europa resolve settles what it can"
                 % name) for name in _conflict_markers(root, build)]
    if any(message.startswith("0-build.md ") for _, message in markers):
        return markers  # the state file cannot be read until they are gone
    lost = _vanished(root, build)
    damage = _damaged(root, build)
    if not damage:
        return markers + lost + _validate(root, build)
    if any(message.startswith("0-build.md ") for _, message in damage):
        return markers + damage + lost  # the state file cannot be read until it is restored
    # the completeness checks would read the loss as work not yet done, and ask for new content
    return markers + damage + lost + bookkeeping_only(_validate(root, build))


# A phase or state document, by name: 1-scope.md, 0-iteration.md.
PHASE_DOCUMENT = re.compile(r"^\d-[a-z-]+\.md$")
HEADING = re.compile(r"^#{2,4}\s+(.+?)\s*$")


def _damaged(root, build):
    """C33: a document emptied or cut short, as a bad write leaves it. Truncation takes the tail,
    so a document of a build of iterations or a lite build that lacks its template's last heading
    is cut short. Old flat builds are only tested for emptiness: their templates have changed."""
    folder = layout.build_dir(root, build)
    try:
        fm = state.read(layout.state_path(root, build))[0]
        kind = "lite" if model.is_lite(fm) else "nested" if model.has_iterations(fm) else None
    except (OSError, state.StateError):
        kind = None
    problems = []
    for here, folders, files in os.walk(folder):
        folders.sort()
        for name in sorted(files):
            if not PHASE_DOCUMENT.match(name):
                continue
            path = os.path.join(here, name)
            label = os.path.relpath(path, folder)
            text = _read(path)
            if not text.strip():
                problems.append(("C33", "%s is empty. Restore it from git or from the session "
                                        "that wrote it; never write it afresh to satisfy check"
                                 % label))
                continue
            wanted = _template_headings(kind, name)
            have = _headings(text)
            if not wanted or wanted[-1] in have:
                continue
            missing = [h for h in wanted if h not in have]
            problems.append(("C33", "%s ends without its %r heading, so it looks cut short "
                                    "(missing: %s). Restore it from git or from the session that "
                                    "wrote it; never write the missing sections afresh"
                             % (label, wanted[-1], ", ".join(missing))))
    return problems


def _template_headings(kind, name):
    """The section headings of the template a document was made from, in order; [] if none."""
    if name.startswith("0-"):
        return []  # a state file is read by its front matter, not its sections
    if kind == "lite":
        template = "lite/%s" % name
    elif kind == "nested" and name in ("1-scope.md", "5-publish.md"):
        template = "build/%s" % name
    elif kind == "nested":
        template = "iteration/%s" % name
    else:
        return []
    if not os.path.exists(os.path.join(docs.TEMPLATES, template)):
        return []
    names = []
    for line in state.strip_comments(docs.template(template, {})).split("\n"):
        match = HEADING.match(line)
        if match:
            names.append(_heading_name(match.group(1)))
    return names


def _headings(text):
    return {_heading_name(m.group(1)) for m in map(HEADING.match, text.split("\n")) if m}


def _heading_name(heading):
    """A heading as compared: before any dash aside, under its current name, any case."""
    name = re.split(r"\s+[—–-]\s+", heading.replace("’", "'"))[0].strip()
    return model.HEADING_ALIASES.get(name, name).lower()


def _vanished(root, build):
    """C34: a requirement id the scope once held is gone, and no dated Edit log line names it.
    Coverage (C27) counts only the rows that remain, so a deleted row would otherwise pass. Each
    check adds the ids it sees to an untracked list under the repository's git folder."""
    folder = layout.build_dir(root, build)
    scope = next((os.path.join(folder, name) for name in ("1-scope.md", "1-requirements.md")
                  if os.path.exists(os.path.join(folder, name))), None)
    git_dir = gitread.read(root, "rev-parse", "--absolute-git-dir", tolerate_failure=True).strip()
    if scope is None or not git_dir:
        return []
    memory = os.path.join(git_dir, "europa", "requirement-ids", "%s.json" % build)
    text = _read(scope)
    present = {m.group(1) for m in map(ROW_ID.match, text.split("\n")) if m}
    known = _remembered(memory)
    if not present <= known:
        _remember(memory, known | present)
    logged = "\n".join(line for line in _section(text, EDIT_LOG_HEADING) or []
                       if DATED_ENTRY.match(line))
    gone = [rid for rid in sorted(known - present, key=lambda rid: ("MSCW".index(rid[0]),
                                                                  int(rid[1:])))
            if not re.search(r"\b%s\b" % rid, logged)]
    if not gone:
        return []
    return [("C34", "%s %s in %s and %s gone, and no dated Edit log line names %s. Restore what "
                    "was lost; for a row the developer dropped, say so in the Edit log "
                    "(- **YYYY-MM-DD** — %s dropped: why)"
             % (", ".join(gone), "was" if len(gone) == 1 else "were", os.path.basename(scope),
                "is" if len(gone) == 1 else "are", "it" if len(gone) == 1 else "them", gone[0]))]


def _remembered(path):
    """The ids recorded for a scope. A missing or unreadable record is an empty one: it costs a
    missed C34, never a false one."""
    try:
        with open(path, encoding="utf-8") as fh:
            return set(json.load(fh))
    except (OSError, ValueError, TypeError):
        return set()


def _remember(path, ids):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scratch = path + ".tmp"
    with open(scratch, "w", encoding="utf-8") as fh:
        json.dump(sorted(ids), fh)
    os.replace(scratch, path)


def _conflict_markers(root, build):
    """The build's documents, relative to its folder, that hold a merge conflict marker."""
    folder = layout.build_dir(root, build)
    found = []
    for here, _, files in os.walk(folder):
        for name in sorted(files):
            if not name.endswith(".md"):
                continue
            try:
                with open(os.path.join(here, name), encoding="utf-8") as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            if cmd_resolve.has_markers(text):
                found.append(os.path.relpath(os.path.join(here, name), folder))
    return sorted(found)


def _validate(root, build):
    problems = []
    path = layout.state_path(root, build)
    if not os.path.exists(path):
        return [("C1", "no state file at %s" % os.path.relpath(path, root))]
    try:
        fm, body = state.read(path)
    except state.StateError as exc:
        return [("C1", "state file front matter: %s" % exc)]
    if model.has_iterations(fm):
        return _validate_nested(root, build, fm, body)
    if model.is_lite(fm):
        return _validate_lite(root, build, fm, body)

    problems += _front_matter(fm, build)
    problems += _dates(fm)
    problems += _signoff_consistency(fm)
    small = fm.get("size") == "small"
    own = _own_work(fm)
    problems += _published_by(root, build, fm)  # C30
    if not small:
        problems += _documents_exist(root, build, own)
        problems += _requirements(root, build, fm)
        problems += _agreed(root, build, fm)
        problems += _design(root, build, fm)
        problems += _acceptance(root, build, fm)
        problems += _edit_logs(root, build, own)
        problems += _review(root, build, fm)
        problems += _requirements_met(root, build, fm)
        problems += _owed_to_publish(root, build, own)
    problems += _questions(root, build, fm, body)
    problems += _no_todos(root, build, own, small)
    problems += _tag(root, build, fm)
    problems += _accepted(root, fm)
    problems += _brief(root, fm)
    problems += _links(root, build)
    if fm.get("status") == "abandoned":
        # It will never finish, so it is never held to completeness; its record must still be
        # consistent and its links still resolve.
        return bookkeeping_only(problems)
    return problems


def _validate_nested(root, build, fm, body):
    """A build made of iterations: the build's own state, scope and publish, then each iteration."""
    problems = _state_keys(fm, model.BUILD_REQUIRED_KEYS, model.BUILD_PHASES, "build", build,
                           "0-build.md")
    problems += _dates(fm)
    problems += _nested_signoffs(fm)
    phase = fm.get("phase")
    signed = fm.get("signed_off", [])
    folder = layout.build_dir(root, build)
    scope = os.path.join(folder, "1-scope.md")
    publish = os.path.join(folder, "5-publish.md")

    # C6, C19, C12: the build's own documents
    for name, path, wanted in (("1-scope", scope, True),
                               ("5-publish", publish, phase == "5-publish" or "5-publish" in signed)):
        if not wanted:
            continue
        if name == "1-scope" and phase == "1-scope" and not os.path.exists(path) \
                and fm.get("status") == "in-progress" and "1-scope" not in signed:
            continue  # a new build: phase 1-scope makes the document
        if not os.path.exists(path):
            problems.append(("C6", "%s.md does not exist" % name))
            continue
        problems += _edit_log_problems(path, "%s.md" % name)
        if name in signed:
            problems += _todo_problems(path, "%s.md" % name)

    scope_text = _read(scope) if os.path.exists(scope) else None
    if scope_text is not None:
        problems += _moscow_problems(scope_text)  # C7, C8
        problems += _wont_destinations(scope_text)  # C8
        problems += _agreed_problems(scope_text)  # C22
    declared = state.open_questions(body)
    problems += _questions_in(root, [p for p in (scope, publish, layout.state_path(root, build))
                                     if os.path.exists(p)], declared, fm.get("blocked_on", []))

    iterations = {}
    for name in layout.iterations(root, build):
        found = _iteration_state(root, build, name)
        if isinstance(found, list):
            problems += found
            continue
        iterations[name] = found
        problems += _validate_iteration(root, build, name, found[0], found[1], scope_text, declared)

    current = nested.current(fm)
    if current and current not in layout.iterations(root, build):
        problems.append(("C28", "iteration: names %s, which is not an iteration folder of this "
                                "build" % current))
    problems += _one_in_progress(fm, iterations)  # C28
    problems += _adopted_problems(root, build, fm)  # C30
    if phase == "5-publish":
        problems += coverage(root, build)  # C27
        problems += _owed_to_live(root, build, fm, iterations, publish)  # C25
    building = phase == "5-publish" or any(
        ifm.get("phase") in ("3-code", "4-review") for ifm, _ in iterations.values())
    problems += _brief(root, fm, building)
    problems += _links(root, build)
    if model.finished(fm):
        problems += _tag(root, build, fm)  # C13
    if fm.get("status") == "abandoned":
        return bookkeeping_only(problems)
    return problems


def _validate_lite(root, build, fm, body):
    """A lite build: every phase in one folder, signed off in order, at
    the build's own level, and the content of each phase document it has reached."""
    problems = _state_keys(fm, model.BUILD_REQUIRED_KEYS, model.LITE_PHASES, "build", build,
                           "0-build.md")
    problems += _dates(fm)
    problems += _signoff_consistency(fm)
    fresh = fm.get("phase") == "1-scope" and fm.get("status") == "in-progress" \
        and not fm.get("signed_off")
    if not fresh:  # a new build: phase 1-scope makes the document
        problems += _documents_exist(root, build, fm)
    problems += _lite_content(root, build, fm)
    problems += _edit_logs(root, build, fm)
    problems += _questions(root, build, fm, body)
    problems += _no_todos(root, build, fm, False)
    problems += _accepted(root, fm)
    building = model.phase_index(fm.get("phase"), fm) >= model.phase_index("3-code", fm)
    problems += _brief(root, fm, building)
    problems += _links(root, build)
    problems += _tag(root, build, fm)
    if fm.get("status") == "abandoned":
        return bookkeeping_only(problems)
    return problems


# --- Lite builds: what the documents say ---------------

# A result or verdict that is not one yet, in a lite build or a build made of iterations.
# Stricter than NOT_A_VERDICT, which old flat builds keep as it was: "Awaiting the
# developer's report" is a placeholder, not a result.
PENDING = re.compile(r"^(|-|—|\?|pending|todo|tbd|awaiting\b.*|not (yet )?run\b.*|waits\b.*)$", re.I)
# An agent check the agent could not produce evidence for: a risk the developer accepts at the
# gate it is signed off at.
RISK_ACCEPTED = re.compile(r"^not checked:\s*risk accepted\s*\(score\s*(\d)\)", re.I)
CITES_EVIDENCE = re.compile(r"\bevidence\b", re.I)
CHECKS_HEADING = re.compile(r"^#{2,4}\s+Checks\b", re.I)
NO_REVIEW_CHANGE = re.compile(r"\bnone\b.*review changed nothing", re.I)
FIXED_IN_REVIEW = re.compile(r"\bfixed\b", re.I)
# A Won't-have that waits for a later iteration: a lite build has none.
NAMES_AN_ITERATION = re.compile(r"\biterations?\b", re.I)


def who_checks(likelihood, impact):
    """High impact always goes to the developer; otherwise a score of 4 or more does."""
    return "Developer" if impact == 3 or likelihood * impact >= 4 else "Agent"


def _rating(cell):
    found = re.search(r"[1-3]", cell)
    return int(found.group(0)) if found else None


def _reached(fm, phase):
    """Whether a lite build has reached a phase: in it, past it, or signed it off."""
    return model.phase_index(fm.get("phase"), fm) >= model.phase_index(phase, fm) \
        or phase in fm.get("signed_off", [])


def _lite_content(root, build, fm):
    """The content checks of a lite build, phase by phase, for each phase it has reached."""
    def doc(phase):
        path = layout.phase_path(root, build, phase)
        return _read(path) if os.path.exists(path) else None

    problems = []
    scope = doc("1-scope")
    rows = _requirement_rows(scope) if scope is not None else {}
    musts = [rid for rid in rows if rid.startswith("M")]
    if scope is not None:
        problems += _moscow_problems(scope)  # C7, C8
        problems += _wont_destinations(scope)  # C8
        problems += _lite_wont_iterations(scope)  # C8
        # no C22: a lite scope is agreed as a whole when it is signed off

    design = doc("2-design") if _reached(fm, "2-design") else None
    if design is not None:
        problems += _design_problems(design, musts)
        planned = _rated(design, CHECKS_HEADING, "2-design.md Checks", False)
        problems += planned[1]
        unplanned = [m for m in musts if m not in planned[0]]
        if unplanned:
            problems.append(("C31", "2-design.md Checks plans no check for %s"
                             % ", ".join(unplanned)))

    code = doc("3-code") if _reached(fm, "3-code") else None
    if code is not None:
        accepted, found = _rated(code, ACCEPTANCE_HEADING, "3-code.md Acceptance", True)
        problems += found
        problems += [("C17", "%s has no row in the acceptance table" % m)
                     for m in musts if m not in accepted]

    review = doc("4-review") if _reached(fm, "4-review") else None
    if review is not None:
        problems += _lite_review(review, rows)

    if fm.get("phase") == "5-publish" and review is not None:
        publish = doc("5-publish") or ""
        problems += _lite_owed(root, review, publish)
    return problems


def _lite_wont_iterations(text):
    """C8 for a lite build: it has no later iteration for a Won't-have to wait for."""
    problems = []
    for current, line in _by_section(text):
        match = ROW_ID.match(line)
        if current == "W" and match and NAMES_AN_ITERATION.search(_cells(line)[-1]):
            problems.append(("C8", "%s waits for a later iteration, but a lite build has none: "
                                   "send it to someone else's system or Drop it, or make this a "
                                   "build made of iterations (europa promote, before code starts)"
                             % match.group(1)))
    return problems


def _rated(text, heading, label, results):
    """C31 for one table of rated checks: each row's likelihood and impact are 1 to 3,
    its Who is the one the rating gives, and -- where the table has results -- a Developer row has
    a real result, and an Agent row cites its evidence or records a risk the developer accepts.
    Returns (the ids with a row, problems)."""
    lines = _section(text, heading)
    if lines is None:
        return set(), [("C31", "%s: the section is missing" % label)]
    table = [l for l in lines if l.strip().startswith("|")]
    if len(table) < 2:
        return set(), [("C31", "%s has no table of rated checks" % label)]
    header = [c.lower() for c in _cells(table[0])]
    try:
        li, ii, wi = header.index("likelihood"), header.index("impact"), header.index("who")
    except ValueError:
        return set(), [("C31", "%s needs Likelihood, Impact and Who columns" % label)]
    ri = header.index("result") if "result" in header else None
    if results and ri is None:
        return set(), [("C31", "%s needs a Result column" % label)]

    ids, problems = set(), []
    has_evidence = bool(EVIDENCE.search(text))
    for row in table[2:]:
        cells = _cells(row)
        if len(cells) < len(header):
            problems.append(("C31", "%s: a row has too few cells: %s" % (label, row.strip()[:60])))
            continue
        rid = cells[0] or "?"
        ids.add(rid)
        likelihood, impact = _rating(cells[li]), _rating(cells[ii])
        if likelihood is None or impact is None:
            problems.append(("C31", "%s %s: likelihood and impact are each 1, 2 or 3"
                             % (label, rid)))
            continue
        who = who_checks(likelihood, impact)
        if not cells[wi].lower().startswith(who.lower()):
            problems.append(("C31", "%s %s: Who is %r, but likelihood %d x impact %d gives %s"
                             % (label, rid, cells[wi], likelihood, impact, who)))
        if not results:
            continue
        result = _plain(cells[ri])
        accepted = RISK_ACCEPTED.match(result)
        if PENDING.match(result):
            problems.append(("C31", "%s %s has no result yet" % (label, rid)))
        elif accepted and who == "Developer":
            problems.append(("C31", "%s %s is the developer's check; only an agent check can be "
                                    "a risk accepted" % (label, rid)))
        elif accepted and int(accepted.group(1)) != likelihood * impact:
            problems.append(("C31", "%s %s: the accepted risk says score %s, but its score is %d"
                             % (label, rid, accepted.group(1), likelihood * impact)))
        elif who == "Agent" and not accepted and not (CITES_EVIDENCE.search(result)
                                                      and has_evidence):
            problems.append(("C31", "%s %s is an agent check: quote its evidence (europa evidence) "
                                    "and cite it, or record \"Not checked: risk accepted (score %d)\""
                             % (label, rid, likelihood * impact)))
    return ids, problems


def _lite_review(text, rows):
    """C20 and C24 for a lite build's review: final acceptance covers only what review
    changed, and every requirement has a verdict for the build as reviewed."""
    problems = []
    lines = _section(text, FINAL_ACCEPTANCE_HEADING)
    if lines is None:
        problems.append(("C20", "4-review.md has no Final acceptance section"))
    else:
        table_rows = _rows(lines)
        issues = _section(text, ISSUES_HEADING) or []
        fixed = [_cells(r)[0] for r in _rows(issues) if FIXED_IN_REVIEW.search(_cells(r)[-1])]
        if table_rows:
            problems += _rated(text, FINAL_ACCEPTANCE_HEADING, "4-review.md Final acceptance",
                               True)[1]
        elif fixed:
            problems.append(("C20", "review changed the build (%s) but Final acceptance has no "
                                    "row for the change" % ", ".join(f[:40] for f in fixed)))
        elif not NO_REVIEW_CHANGE.search("\n".join(lines)):
            problems.append(("C20", "Final acceptance has no rows: write \"None: review changed "
                                    "nothing.\" when review made no change"))
    steps = _section(text, NEXT_STEPS_HEADING)
    if not steps or not "".join(steps).strip():
        problems.append(("C20", "4-review.md has no Next steps: say what is left of this build"))

    problems += _met_problems(_met_table(text), rows, "build",
                              lambda cell: not PENDING.match(cell))
    return problems


def _lite_owed(root, review, publish):
    """C25 for a lite build: what review owes to publish has a delivery test row, rated and with
    a result (C31)."""
    owed = _owing(_met_table(review))
    if not owed:
        return []
    test = _delivery_test(root)
    ids, problems = _rated(publish, DELIVERY_TEST_HEADING, "5-publish.md Delivery test", True)
    problems += [("C25", "review owes %s to publish, but the %s has no row for it" % (rid, test))
                 for rid in owed if rid not in ids]
    return problems


def risk_accepted(text):
    """The rated rows of a document recorded as a risk the developer accepts, as
    "<id> (score n)", for signoff to put before the developer."""
    found = []
    for line in text.split("\n"):
        cells = _cells(line) if line.strip().startswith("|") else []
        for cell in cells[1:]:
            match = RISK_ACCEPTED.match(_plain(cell))
            if match:
                found.append("%s (score %s)" % (cells[0], match.group(1)))
    return found


def _nested_signoffs(fm):
    """C5 for a build made of iterations: its own sign-offs agree with its phase."""
    phase, signed, forced = fm.get("phase"), fm.get("signed_off", []), fm.get("forced", [])
    problems = [("C5", "signed_off names %r, which is not a phase of the build itself" % bad)
                for bad in signed if bad not in model.BUILD_SIGNED_PHASES]
    if phase in ("iterating", "5-publish") and "1-scope" not in signed and phase not in forced:
        problems.append(("C5", "%s but 1-scope never signed off" % phase))
    if fm.get("status") == "signed-off" and phase not in signed:
        problems.append(("C5", "status is signed-off but %s is not in signed_off" % phase))
    return problems


def _iteration_state(root, build, name):
    """(front matter, body) of an iteration, or a list of the problems reading it."""
    path = layout.iteration_state_path(root, build, name)
    where = "%s/0-iteration.md" % name
    if not os.path.exists(path):
        return [("C1", "%s does not exist" % where)]
    try:
        return state.read(path)
    except state.StateError as exc:
        return [("C1", "%s front matter: %s" % (where, exc))]


def _validate_iteration(root, build, name, ifm, ibody, scope_text, build_declared):
    """One iteration: its state, its documents, and the requirements it takes."""
    where = "%s/0-iteration.md" % name
    folder = layout.iteration_dir(root, build, name)
    problems = _state_keys(ifm, model.ITERATION_REQUIRED_KEYS, model.ITERATION_PHASES,
                           "iteration", name, where)
    problems += [(code, "%s: %s" % (where, message)) for code, message in _dates(ifm)]

    order = model.ITERATION_PHASES
    phase, signed, forced = ifm.get("phase"), ifm.get("signed_off", []), ifm.get("forced", [])
    own = []  # problems about this iteration's work, prefixed with its name below
    for bad in [p for p in signed if p not in order]:
        own.append(("C5", "signed_off names %r, which is not an iteration phase" % bad))
    if phase in order:
        missing = [p for p in order[:order.index(phase)] if p not in signed]
        if missing and phase not in forced:
            own.append(("C5", "in %s but %s never signed off" % (phase, ", ".join(missing))))
    if ifm.get("status") == "signed-off" and phase not in signed:
        own.append(("C5", "status is signed-off but %s is not in signed_off" % phase))

    def doc(p):
        return os.path.join(folder, "%s.md" % p)

    for p in sorted(set(signed + ([phase] if phase in order else [])), key=order.index):
        if p not in order:
            continue
        if not os.path.exists(doc(p)):
            own.append(("C6", "%s.md does not exist" % p))
            continue
        own += _edit_log_problems(doc(p), "%s.md" % p)
        if p in signed:
            own += _todo_problems(doc(p), "%s.md" % p)

    takes = ifm.get("takes", [])
    scope_ids = set(_requirement_rows(scope_text)) if scope_text is not None else None
    if scope_ids is not None:
        unknown = [rid for rid in takes if rid not in scope_ids]
        if unknown:
            own.append(("C29", "takes %s, which %s not a Must, Should or Could in 1-scope.md; a "
                               "requirement must be in the agreed scope before it is built"
                        % (", ".join(unknown), "is" if len(unknown) == 1 else "are")))
    musts = [rid for rid in takes if rid.startswith("M")]
    # design content is held to account at design's sign-off and once it is signed; an iteration
    # forced past design is not (forced: records that)
    if os.path.exists(doc("2-design")) and (phase == "2-design" or "2-design" in signed):
        design = _read(doc("2-design"))
        if not takes:
            own.append(("C9", "takes: lists no requirements; the design says which requirements "
                              "of the scope this iteration takes, and takes: records them"))
        own += _design_problems(design, takes)
    if phase in ("3-code", "4-review") and os.path.exists(doc("3-code")):
        own += _acceptance_problems(_read(doc("3-code")), musts, _done)  # C17
    own += _accepted(root, ifm)  # C18
    if phase == "4-review" and os.path.exists(doc("4-review")):
        own += _review_problems(_read(doc("4-review")), real=_done)  # C20
        own += _met_problems(_met_rows_at(doc("4-review")), takes, "iteration", _done)  # C24

    declared = build_declared | state.open_questions(ibody)
    docs = [layout.iteration_state_path(root, build, name)] + [
        doc(p) for p in order if os.path.exists(doc(p))]
    own += _questions_in(root, docs, declared, ifm.get("blocked_on", []))
    problems += [(code, "%s: %s" % (name, message)) for code, message in own]
    if ifm.get("status") == "abandoned":
        return bookkeeping_only(problems)
    return problems


def _questions_in(root, paths, declared, blocked_on):
    """C11: every O<n> these documents mention, and every blocked_on, is a declared question."""
    referenced = set()
    for path in paths:
        referenced |= set(re.findall(r"\bO\d+\b", _read(path)))
    problems = [("C11", "%s is referenced but not in the state file's open questions" % ref)
                for ref in sorted(referenced - declared)]
    problems += [("C11", "blocked_on names %s, which is not an open question" % ref)
                 for ref in sorted(set(blocked_on) - declared)]
    return problems


def _one_in_progress(fm, iterations):
    """C28: at most one iteration is unfinished, and the build's iteration: names it."""
    unfinished = sorted(n for n, (ifm, _) in iterations.items() if not nested.done(ifm))
    current = nested.current(fm)
    problems = []
    if len(unfinished) > 1:
        problems.append(("C28", "%s are all in progress; one iteration at a time"
                                % ", ".join(unfinished)))
    if current and current in iterations and current not in unfinished:
        problems.append(("C28", "iteration: names %s, which is finished; clear it" % current))
    for name in unfinished:
        if name != current:
            problems.append(("C28", "%s is in progress but the build's iteration: does not name "
                                    "it" % name))
    numbers = {}
    for name in iterations:
        numbers.setdefault(build_id.iteration_number(name), []).append(name)
    for number, names in sorted(numbers.items()):
        if len(names) > 1:
            # two branches each started the next iteration; one must be renumbered by hand
            problems.append(("C28", "%s share the number %02d; renumber one (git mv) and its "
                                    "links" % (" and ".join(sorted(names)), number)))
    return problems


# A verdict that says a requirement is not met, although it is a real verdict.
NOT_MET = re.compile(r"^(fail|not\b)", re.I)


def coverage(root, build):
    """C27: every Must, Should and Could in the scope is met by an iteration that passed review.

    Run when the build goes to publish and at publish's sign-off. A requirement the build will not
    deliver after all leaves the scope by amendment, into the Won't-have list with a destination;
    it is never quietly left unmet.
    """
    path = os.path.join(layout.build_dir(root, build), "1-scope.md")
    if not os.path.exists(path):
        return [("C27", "1-scope.md does not exist, so nothing can be shown as met")]
    rows = _requirement_rows(_read(path))
    wanted = list(rows)
    met, why = {}, {}
    for name in layout.iterations(root, build):
        found = _iteration_state(root, build, name)
        if isinstance(found, list) or not nested.done(found[0]) \
                or found[0].get("status") == "abandoned":
            continue
        rows = _met_rows_at(os.path.join(layout.iteration_dir(root, build, name), "4-review.md"))
        for rid in found[0].get("takes", []):
            verdict = _met_verdict((rows or {}).get(rid))
            if _passed(verdict):
                met.setdefault(rid, name)
    # an adopted build meets the scope rows that cite one of its requirements, <id>/<M3>,
    # with the verdict its own review gave
    fm = state.read(layout.state_path(root, build))[0]
    for old in adoptable(root, fm):
        verdicts = _met_rows(root, old) or {}
        for rid, cells in rows.items():
            for cited in _cites(old).findall(" | ".join(cells)):
                found = verdicts.get(cited)
                verdict = _met_verdict(found)
                if _passed(verdict):
                    met.setdefault(rid, old)
                else:
                    why.setdefault(rid, []).append(
                        "%s/%s %s" % (_short(old), cited, "has no row in that build's Requirements "
                                      "met" if not found else "is not a pass there (%s)" % verdict))
    return [("C27", "%s is in the scope but nothing that passed review meets it%s"
             % (rid, ": " + "; ".join(why[rid]) if rid in why else ""))
            for rid in wanted if rid not in met]


def _met_verdict(cells):
    """A Requirements met row's verdict now, marks stripped; "" for no row."""
    return _plain(cells[3]) if cells and len(cells) > 3 else ""


def _passed(verdict):
    return _done(verdict) and not NOT_MET.match(verdict)


def _short(build):
    """The id documents cite a build by: the folder name without its slug, for an old build."""
    found = build_id.parse(build)
    return found[0] if found else build


def _cites(build, rid=None):
    """<id>/<requirement> or <folder>/<requirement>, citing a requirement of an adopted build:
    any of them, captured, or the one named."""
    names = sorted({build, _short(build)}, key=len, reverse=True)
    wanted = re.escape(rid) if rid else r"([MSC]\d+)"
    return re.compile(r"(?<![\w.-])(?:%s)/%s\b" % ("|".join(re.escape(n) for n in names), wanted))


def adoptable(root, fm):
    """The adopted builds that can stand as iterations: old flat builds, review signed off, not
    abandoned. C30 reports the rest."""
    found = []
    for old in fm.get("adopted", []):
        try:
            ofm = state.read(layout.state_path(root, old))[0]
        except (OSError, state.StateError):
            continue
        if not model.has_iterations(ofm) and ofm.get("status") != "abandoned" \
                and "4-review" in ofm.get("signed_off", []):
            found.append(old)
    return found


def adopted_elsewhere(root, old, besides):
    """The builds of iterations, other than besides, that adopt old."""
    found = []
    for other in layout.builds(root):
        if other == besides or not layout.is_nested(root, other):
            continue
        try:
            ofm = state.read(layout.state_path(root, other))[0]
        except (OSError, state.StateError):
            continue
        if old in ofm.get("adopted", []):
            found.append(other)
    return found


def adoption_problem(root, old):
    """Why old cannot be adopted, or None."""
    if old not in layout.builds(root):
        return "%s is not a build in this repository" % old
    try:
        ofm = state.read(layout.state_path(root, old))[0]
    except (OSError, state.StateError):
        return "%s's state file cannot be read" % old
    if model.has_iterations(ofm):
        return "%s is a build made of iterations; only old flat builds are adopted" % old
    if model.is_lite(ofm):
        return "%s is a lite build; only old flat builds are adopted" % old
    if ofm.get("status") == "abandoned":
        return "%s is abandoned" % old
    if "4-review" not in ofm.get("signed_off", []):
        return "%s has not signed off its review; an adopted build counts as an iteration that " \
               "passed review" % old
    if model.finished(ofm) and not (ofm.get("published_by") or "").strip():
        return "%s is complete: it signed off its own publish, so it is live already and " \
               "goes live with no other build" % old
    return None


def _adopted_problems(root, build, fm):
    """C30: every adopted build is an old flat build whose review is signed off, adopted once."""
    problems, seen = [], set()
    finished = model.finished(fm)
    for old in fm.get("adopted", []):
        if old in seen:
            problems.append(("C30", "%s is adopted twice" % old))
        seen.add(old)
        reason = adoption_problem(root, old)
        if reason and not (finished and old in layout.builds(root)):
            problems.append(("C30", reason))
        for other in adopted_elsewhere(root, old, build):
            problems.append(("C30", "%s is adopted by %s too; a build goes live once" % (old, other)))
    return problems


def _published_by(root, build, fm):
    """C30 from the old build's side: published_by names the build that adopted it."""
    by = (fm.get("published_by") or "").strip()
    if not by:
        return []
    try:
        bfm = state.read(layout.state_path(root, by))[0]
    except (OSError, state.StateError):
        return [("C30", "published_by names %s, which is not a build here" % by)]
    if build not in bfm.get("adopted", []):
        return [("C30", "published_by names %s, which does not adopt this build" % by)]
    return []


def _own_work(fm):
    """The build as far as its own documents go. An adopted build went live with the build that
    adopted it (published_by), so its publish -- the document and what review owed to it -- is
    that build's, not its own."""
    if not (fm.get("published_by") or "").strip():
        return fm
    view = dict(fm)
    view["signed_off"] = [p for p in fm.get("signed_off", []) if p != "5-publish"]
    view["phase"] = "4-review"
    return view


def _owed_to_live(root, build, fm, iterations, publish):
    """C25 for a build made of iterations: everything an iteration's review owes to publish has a
    row in the build's delivery test, with a result. An adopted build's owed rows are cited as
    <id>/<requirement>, since its ids repeat other builds'."""
    owed = []  # (whose review, the id as the delivery test cites it, a pattern finding it)
    for name, (ifm, _) in sorted(iterations.items()):
        if not nested.done(ifm) or ifm.get("status") == "abandoned":
            continue
        rows = _met_rows_at(os.path.join(layout.iteration_dir(root, build, name), "4-review.md"))
        owed += [(name, rid, re.compile(r"\b%s\b" % rid)) for rid in _owing(rows)]
    for old in adoptable(root, fm):
        owed += [(_short(old), "%s/%s" % (_short(old), rid), _cites(old, rid))
                 for rid in _owing(_met_rows(root, old))]
    if not owed:
        return []
    lines = _section(_read(publish), DELIVERY_TEST_HEADING) if os.path.exists(publish) else None
    rows = _rows(lines or [])
    test = _delivery_test(root)
    problems = []
    for name, rid, pattern in owed:
        proving = [r for r in rows if pattern.search(r)]
        if not proving:
            problems.append(("C25", "the review of %s owes %s to publish, but the %s has no row "
                                    "for it" % (name, rid, test)))
        elif not any(_done(_cells(r)[-1]) for r in proving):
            problems.append(("C25", "%s's %s row has no result yet" % (rid, test)))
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
    for key in model.RETIRED_KEYS:
        if key in fm:
            problems.append(("C1", "%s has %s:, but versions are gone: a build goes out as "
                                   "itself and is tagged build/<name>. Remove the line"
                             % (where, key)))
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
    order = model.phases(fm)
    if phase not in order:
        return []
    signed = fm.get("signed_off", [])
    forced = fm.get("forced", [])
    problems = []
    for bad in [p for p in signed if p not in order]:
        problems.append(("C5", "signed_off names %r, which is not a phase" % bad))
    missing = [p for p in model.phases_before(phase, fm) if p not in signed]
    if missing and phase not in forced:
        problems.append(("C5", "in %s but %s never signed off" % (phase, ", ".join(missing))))
    if fm.get("status") == "signed-off" and phase not in signed:
        problems.append(("C5", "status is signed-off but %s is not in signed_off" % phase))
    return problems


def _documents_exist(root, build, fm):
    phase = fm.get("phase")
    wanted = list(fm.get("signed_off", []))
    if phase in model.phases(fm):
        wanted.append(phase)
    problems = []
    for want in sorted(set(wanted), key=lambda p: model.phase_index(p, fm)):
        if not os.path.exists(layout.phase_path(root, build, want)):
            problems.append(("C6", "%s.md does not exist" % want))
    return problems


def _by_section(text):
    """(M, S, C, W or None, line) for each line that is not a MoSCoW heading."""
    current = None
    for line in text.split("\n"):
        heading = [letter for pattern, letter in MOSCOW_HEADINGS if pattern.match(line)]
        if heading:
            current = heading[0]
            continue
        if line.startswith("#"):
            current = None
        yield current, line


def _moscow(text):
    """Requirement ids by MoSCoW section, plus any id found outside one."""
    sections = {letter: [] for _, letter in MOSCOW_HEADINGS}
    rows_in_section = {letter: 0 for _, letter in MOSCOW_HEADINGS}
    stray = []
    for current, line in _by_section(text):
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
    return _moscow_problems(_read(path))


def _moscow_problems(text):
    """C7 and C8 for a requirements or scope document."""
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


# A Won't-have destination that hands the work to another build: the word, or a build's name.
NAMES_A_BUILD = re.compile(r"\bbuilds?\b|\b[A-Z]{2}\d{6}\.|\b\d{4}-\d{2}-\d{2}\.", re.I)


def _wont_destinations(text):
    """C8 for a build made of iterations: a Won't-have row goes to a later iteration of this
    build, to someone else's system, or is Dropped -- never to another build. Each build stands
    alone, and no build decides the scope of another."""
    problems = []
    for current, line in _by_section(text):
        match = ROW_ID.match(line)
        if current == "W" and match:
            where = _cells(line)[-1]
            if NAMES_A_BUILD.search(where):
                problems.append(("C8", "%s goes to %r. A Won't-have can wait for a later iteration "
                                       "of this build, go to someone else's system, or be Dropped, "
                                       "but never go to another build: no build decides the scope "
                                       "of another" % (match.group(1), where)))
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


def _plain(cell):
    """A cell without its emphasis and code marks."""
    return re.sub(r"[*_`]", "", cell).strip()


def _real(cell):
    """A cell that records something done, not a placeholder. Old flat builds' test; a
    lite build or a build made of iterations uses _done. Also the test of whether a build owes
    something to publish: any text in that cell is owed."""
    return not NOT_A_VERDICT.match(_plain(cell))


def _done(cell):
    """A result or verdict that records something done: _real, and not one that is still
    awaited ("Awaiting…", "not run", "waits…"). Lite builds and builds made of iterations."""
    return not PENDING.match(_plain(cell))


def _agreed(root, build, fm):
    """C22 (format 2): every requirement says how it is accepted, and the developer agreed it.

    An agent's reading of a requirement is not the developer's. Nothing enters the scope without
    an explicit yes, except a fix to behaviour already agreed.
    """
    if model.build_format(fm) < 2 or model.phase_index(fm.get("phase")) < 0:
        return []
    path = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(path):
        return []
    return _agreed_problems(_read(path))


def _agreed_problems(text):
    """C22 for a requirements or scope document."""
    problems = []
    for rid, cells in _requirement_rows(text).items():
        if len(cells) < 4:
            problems.append(("C22", "%s has no Accepted by and Agreed columns" % rid))
            continue
        if not _real(cells[2]):
            problems.append(("C22", "%s does not say how it will be accepted" % rid))
        agreed = _plain(cells[3]).lower()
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
    req = layout.phase_path(root, build, "1-requirements")
    musts = [rid for rid, _ in _moscow(_read(req))[0]["M"]] if os.path.exists(req) else []
    return _design_problems(_read(path), musts)


def _design_problems(design, ids):
    """C9: the design mentions each of these requirements. C10: it holds evidence."""
    problems = []
    missing = [rid for rid in ids if not re.search(r"\b%s\b" % re.escape(rid), design)]
    if missing:
        problems.append(("C9", "design never mentions %s" % ", ".join(missing)))
    if not EVIDENCE.search(design):
        problems.append(("C10", "design holds no evidence block. Any claim about a system you do "
                                "not control must quote the command and output that prove it -- "
                                "use: europa evidence <command>"))
    return problems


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
    return _acceptance_problems(_read(dev), musts)


def _acceptance_problems(text, musts, real=_real):
    """C17: each of these Musts has a real verdict in the code document's acceptance table."""
    verdicts = {}
    inside = False
    for line in text.split("\n"):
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
        elif not real(verdict):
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
    if fm.get("phase") in model.phases(fm):
        wanted.append(fm["phase"])
    problems = []
    for phase in sorted(set(wanted), key=lambda p: model.phase_index(p, fm)):
        problems += _edit_log_problems(layout.phase_path(root, build, phase), "%s.md" % phase)
    return problems


def _edit_log_problems(path, label):
    """C19 for one document, named by label in the message."""
    if not os.path.exists(path):
        return []
    lines = _section(_read(path), EDIT_LOG_HEADING)
    if lines is None:
        return [("C19", "%s has no Edit log section" % label)]
    if not any(DATED_ENTRY.match(l) for l in lines):
        return [("C19", "%s has no dated entry in its Edit log "
                        "(- **YYYY-MM-DD** what changed)" % label)]
    return []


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
    return _review_problems(_read(path))


def _review_problems(text, label="4-review.md", real=_real):
    """C20 for one review document."""
    problems = []
    lines = _section(text, FINAL_ACCEPTANCE_HEADING)
    rows = _rows(lines) if lines is not None else []
    if not rows:
        problems.append(("C20", "%s has no final acceptance test recorded" % label))
    for row in rows:
        if not real(_cells(row)[-1]):
            problems.append(("C20", "final acceptance row has no verdict yet: %s" % row.strip()[:60]))
    steps = _section(text, NEXT_STEPS_HEADING)
    if not steps or not "".join(steps).strip():
        problems.append(("C20", "%s has no Next steps: say what the next build should be" % label))
    return problems


def _met_rows(root, build):
    """The review's Requirements met table, as {id: cells}."""
    return _met_rows_at(layout.phase_path(root, build, "4-review"))


def _met_rows_at(path):
    """A review document's Requirements met table, as {id: cells}; None if it has none."""
    return _met_table(_read(path)) if os.path.exists(path) else None


def _met_table(text):
    lines = _section(text, REQUIREMENTS_MET_HEADING)
    if lines is None:
        return None
    rows = {}
    for row in _rows(lines):
        match = ROW_ID.match(row)
        if match:
            rows[match.group(1)] = _cells(row)
    return rows


def _met_problems(met, rids, what, real):
    """C24: each of these requirements has a row in Requirements met, with a verdict now."""
    if met is None:
        return [("C24", "4-review.md has no Requirements met table")]
    problems = []
    for rid in rids:
        cells = met.get(rid)
        if cells is None:
            problems.append(("C24", "%s has no row in Requirements met" % rid))
        elif len(cells) < 4 or not real(cells[3]):
            problems.append(("C24", "%s has no verdict for the %s as reviewed" % (rid, what)))
    return problems


def _owing(met):
    """The requirements a review's Requirements met owes to publish: any text but a dash."""
    return [rid for rid, cells in (met or {}).items()
            if len(cells) > 4 and _real(cells[4]) and not NOTHING_OWED.match(cells[4].strip())]


def _delivery_test(root):
    return "live check" if delivery(brief_facts(root)) == "deploy" else "install test"


def _requirements_met(root, build, fm):
    """C24 (format 2): review states, requirement by requirement, whether the build meets it.

    A requirement whose proof was handed on and never paid is invisible without this table.
    """
    if model.build_format(fm) < 2 or model.phase_index(fm.get("phase")) < model.phase_index("4-review"):
        return []
    req = layout.phase_path(root, build, "1-requirements")
    if not os.path.exists(req):
        return []
    return _met_problems(_met_rows(root, build), _requirement_rows(_read(req)), "build", _real)


def _owed_to_publish(root, build, fm):
    """C25 (format 2): what review owes to publish is proven by the delivery test -- an install
    test for a distributable, a live check for a deployed service."""
    if model.build_format(fm) < 2 or fm.get("phase") != "5-publish":
        return []
    owed = _owing(_met_rows(root, build))
    if not owed:
        return []
    path = layout.phase_path(root, build, "5-publish")
    lines = _section(_read(path), DELIVERY_TEST_HEADING) if os.path.exists(path) else None
    rows = _rows(lines or [])
    test = _delivery_test(root)
    problems = []
    for rid in owed:
        proving = [r for r in rows if re.search(r"\b%s\b" % rid, r)]
        if not proving:
            problems.append(("C25", "review owes %s to publish, but the %s has no row for it"
                                    % (rid, test)))
        elif not any(_real(_cells(r)[-1]) for r in proving):
            problems.append(("C25", "%s's %s row has no result yet" % (rid, test)))
    return problems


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
    return _questions_in(root, _build_docs(root, build), state.open_questions(body),
                         fm.get("blocked_on", []))


def _no_todos(root, build, fm, small):
    problems = []
    targets = [layout.state_path(root, build)] if small else [
        layout.phase_path(root, build, p) for p in fm.get("signed_off", [])]
    if small and fm.get("status") != "signed-off":
        return []
    for path in targets:
        problems += _todo_problems(path, os.path.basename(path))
    return problems


def _todo_problems(path, label):
    """C12 for one signed-off document."""
    if not os.path.exists(path):
        return []
    return [("C12", "%s:%d still says %s in a signed-off phase"
             % (label, number, TODO.search(line).group(1)))
            for number, line in enumerate(_read(path).split("\n"), 1) if TODO.search(line)]


def _tag(root, build, fm):
    complete = all(p in fm.get("signed_off", []) for p in model.phases(fm))
    if not complete:
        return []
    tag = "build/%s" % build
    try:
        found = subprocess.run(["git", "-C", root, "tag", "--list", tag],
                               capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return [("C13", "cannot read git tags to confirm %s" % tag)]
    return [] if found else [("C13", "every phase is signed off but the tag %s does not exist" % tag)]


def _brief(root, fm=None, building=None):
    path = layout.brief_path(root)
    if not os.path.exists(path):
        return [("C14", "no project brief at docs/project.md. europa cannot learn this "
                        "project's commands -- run: /europa docs project")]
    problems = []
    facts = _facts(_read(path))
    if building is None:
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
    if cmd_resolve.unmerged(root):
        return []  # a merge is under way: europa resolve, then the developer, settle it
    blocking = []
    for build in layout.builds(root):
        try:
            fm, _ = state.read(layout.state_path(root, build))
        except (OSError, state.StateError):
            blocking += [(build, code, message) for code, message in validate(root, build)
                         if code in ("C32", "C33")]
            continue
        owner = fm.get("owner", "")
        if owner and me and owner != me:
            continue
        # an abandoned build is still checked, but validate holds it to bookkeeping only
        if fm.get("status") == "signed-off" and model.finished(fm):
            continue
        problems = [(c, m) for c, m in validate(root, build) if c not in MACHINE_ONLY]
        if model.has_iterations(fm):
            # the status that says whether work claims to be done is the working level's: the
            # iteration's while the build is iterating
            try:
                fm = nested.working(root, build, fm)[1]
            except (OSError, state.StateError):
                pass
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
