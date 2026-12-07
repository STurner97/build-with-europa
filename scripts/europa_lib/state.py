"""The state file: flat key: value front matter, prose below, read and written without loss.

Deliberately not YAML. No nesting, no block syntax, no quoting rules to get wrong. Lists are
comma-separated on one line. The body is never touched by anything in here.
"""

import datetime
import re

from . import model

FENCE = "---"


class StateError(Exception):
    pass


def parse(text):
    """Split a document into (front matter dict, body string). Front matter may be absent."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != FENCE:
        return {}, text

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == FENCE:
            end = i
            break
    if end is None:
        raise StateError("front matter opened with --- but never closed")

    fm = {}
    for raw in lines[1:end]:
        if not raw.strip():
            continue
        if ":" not in raw:
            raise StateError("front matter line is not key: value -> %r" % raw)
        key, _, value = raw.partition(":")
        key = key.strip()
        value = value.strip()
        if key in model.LIST_KEYS:
            fm[key] = [v.strip() for v in value.split(",") if v.strip()]
        else:
            fm[key] = value

    body = "\n".join(lines[end + 1:])
    return _read_renamed(fm), body


# Front matter keys that hold phase names, so a renamed phase is translated in all of them.
# signed_off_by holds phase=who pairs; only the phase part is a phase name.
PHASE_KEYS = ["phase", "signed_off", "signed_off_by", "forced", "reopened"]
# Where _read_renamed records the old names a state file used. Never written out.
RENAMED_KEY = "_renamed"


def _swap(value, names):
    """value with its phase part swapped through names; a phase=who pair keeps its who."""
    phase, sep, who = value.partition("=")
    return names.get(phase, phase) + sep + who


def _read_renamed(fm):
    """Old phase names to current ones, remembering which, so render writes the old ones back."""
    used = {}
    for key in PHASE_KEYS:
        values = fm.get(key)
        if values is None:
            continue
        for value in values if isinstance(values, list) else [values]:
            phase = value.partition("=")[0]
            if phase in model.RENAMED:
                used[model.RENAMED[phase]] = phase
        if isinstance(values, list):
            fm[key] = [_swap(v, model.RENAMED) for v in values]
        else:
            fm[key] = _swap(values, model.RENAMED)
    if used:
        fm[RENAMED_KEY] = used
    return fm


def phase_as_written(fm):
    """The build's phase as its state file spells it, for display: an old build's old name."""
    phase = fm.get("phase", "?")
    return fm.get(RENAMED_KEY, {}).get(phase, phase)


def _write_renamed(fm):
    """A copy of fm with the old phase names put back, for a build written under them."""
    used = fm.get(RENAMED_KEY)
    out = {k: v for k, v in fm.items() if not k.startswith("_")}
    if not used:
        return out
    for key in PHASE_KEYS:
        values = out.get(key)
        if isinstance(values, list):
            out[key] = [_swap(v, used) for v in values]
        elif values is not None:
            out[key] = _swap(values, used)
    return out


def render(fm, body):
    """Front matter back to text, in a stable key order so diffs stay small."""
    fm = _write_renamed(fm)
    # a flat build's keys come out in the order they always have; a build made of iterations, or
    # an iteration, leads with the folder it names
    order = [k for k in model.IDENTITY_KEYS if k in fm and k != "build"]
    order = model.REQUIRED_KEYS[:1] + order + model.REQUIRED_KEYS[1:] if "build" in fm \
        else order + model.REQUIRED_KEYS[1:]
    for key in model.OPTIONAL_KEYS:
        if key in fm and key not in order:
            order.insert(order.index("gate"), key)
    for key in fm:
        if key not in order:
            order.append(key)

    out = [FENCE]
    for key in order:
        if key not in fm:
            continue
        value = fm[key]
        if isinstance(value, list):
            value = ", ".join(value)
        out.append("%s: %s" % (key, value))
    out.append(FENCE)
    # the fence owns its newline; the body keeps whatever leading blank line it had, so a
    # read-write cycle is byte-for-byte
    return "\n".join(out) + "\n" + body


def read(path):
    with open(path, encoding="utf-8") as fh:
        return parse(fh.read())


def write(path, fm, body):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(render(fm, body))


def today():
    return datetime.date.today().isoformat()


def touch(fm):
    """Stamp updated. Every subcommand that changes front matter calls this."""
    fm["updated"] = today()
    return fm


def title_of(body):
    """The build's human title, from the state file's first H1: '# Build 01 - Save management'."""
    match = re.search(r"^#\s+(.+)$", body, re.M)
    return match.group(1).strip() if match else ""


def strip_comments(text):
    """Drop HTML comments. Template prompts are instructions to the agent, not content."""
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def open_questions(body):
    """Every O<n> declared in the state file's open questions table."""
    return set(re.findall(r"^\|\s*(O\d+)\s*\|", strip_comments(body), re.M))
