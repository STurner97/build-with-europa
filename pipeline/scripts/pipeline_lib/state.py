"""State files -- a build's 0-build.md, a version's version.md: flat key: value front matter,
prose below, read and written without loss.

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
    return fm, body


def render(fm, body):
    """Front matter back to text, in a stable key order so diffs stay small."""
    versioned = "build" not in fm and "version" in fm
    order = (model.VERSION_REQUIRED_KEYS if versioned else model.REQUIRED_KEYS)[:]
    for key in model.VERSION_OPTIONAL_KEYS if versioned else model.OPTIONAL_KEYS:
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
