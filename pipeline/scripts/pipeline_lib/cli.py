"""The dispatcher. One path for the skills to name, subcommands behind it.

Contracts every subcommand keeps: prints what it changed, one line per change, with every file
it created or updated named by its path from the repo root, so the agent can link it; is
idempotent; exits 0 success / 1 validation failure / 2 usage error; touches only front matter
and generated regions, never prose, except evidence which appends; and never invents content --
a script that writes requirements is a worse agent, not a better script.
"""

import sys

from . import (cmd_abandon, cmd_check, cmd_evidence, cmd_format, cmd_hook, cmd_index, cmd_new,
               cmd_next, cmd_phase, cmd_project, cmd_signoff, cmd_status, cmd_suggest,
               cmd_version, layout, state)

COMMANDS = {
    "version": (cmd_version, "start, rename or show a version: the work that goes live together"),
    "new": (cmd_new, "start a build in the current version"),
    "status": (cmd_status, "where every version and build stands; --all reads every branch"),
    "phase": (cmd_phase, "advance a build's phase, or the version to publish or live"),
    "next": (cmd_next, "set the immediate next action"),
    "signoff": (cmd_signoff, "record the developer's sign-off at the current gate"),
    "abandon": (cmd_abandon, "stop a build for good: keep its documents, roll back its code"),
    "check": (cmd_check, "validate the bookkeeping and the documents"),
    "evidence": (cmd_evidence, "run a command and quote it verbatim into the current document"),
    "format": (cmd_format, "bring documents to the current templates; --upgrade moves old builds"),
    "index": (cmd_index, "regenerate navigation headers and each version's builds list"),
    "project": (cmd_project, "read a fact from the project's own documentation"),
    "suggest": (cmd_suggest, "suggest the files and message for a commit; never makes one"),
    "hook": (cmd_hook, "install or remove the sign-off gate"),
}

RULE = "═" * 66


class Out:
    """Everything the agent learns from a run, without re-reading files."""

    def __init__(self, stream=None, errstream=None):
        self.stream = stream or sys.stdout
        self.errstream = errstream or sys.stderr

    def say(self, message):
        print(message, file=self.stream)

    def fail(self, message):
        print(message, file=self.errstream)

    def usage(self, line):
        self.fail("usage: pipeline %s" % line)

    def banner(self, headline, lines):
        """A gate, or a gate passed, in one shape every time, so it never reads like an ordinary
        status line. The agent quotes it verbatim at the top of its message."""
        self.say(RULE)
        self.say("  %s" % headline)
        self.say(RULE)
        for line in lines:
            self.say("  %s" % line)
        self.say(RULE)


def main(argv, out=None):
    out = out or Out()
    if not argv or argv[0] in ("-h", "--help", "help"):
        _help(out)
        return 0 if argv else 2

    name = argv[0]
    if name not in COMMANDS:
        out.fail("no such subcommand: %s" % name)
        _help(out)
        return 2

    try:
        return COMMANDS[name][0].run(argv[1:], out)
    except layout.LayoutError as exc:
        out.fail(str(exc))
        return 1
    except state.StateError as exc:
        out.fail("state file: %s" % exc)
        return 1
    except FileNotFoundError as exc:
        out.fail("missing file: %s" % exc)
        return 1


def _help(out):
    out.say("pipeline <subcommand> [args]")
    out.say("")
    for name in COMMANDS:
        out.say("  %-9s %s" % (name, COMMANDS[name][1]))
