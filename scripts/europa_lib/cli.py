"""The dispatcher. One path for the europa skill to name, subcommands behind it.

Contracts every subcommand keeps: prints what it changed, one line per change; is idempotent;
exits 0 success / 1 validation failure / 2 usage error; touches only front matter, never prose,
except evidence which appends, and update which fetches into Europa's own checkout; and never
invents content -- a script that writes requirements is a worse agent, not a better script.
"""

import sys

from . import (cmd_abandon, cmd_candidates, cmd_check, cmd_evidence, cmd_format, cmd_history,
               cmd_hook, cmd_id, cmd_index, cmd_iteration, cmd_new, cmd_next, cmd_phase,
               cmd_project, cmd_promote, cmd_git, cmd_resolve, cmd_signoff, cmd_status,
               cmd_update, layout, state)

COMMANDS = {
    "update": (cmd_update, "before new: is a newer Europa available upstream? Never pulls"),
    "new": (cmd_new, "scaffold a build, before anything else happens"),
    "id": (cmd_id, "preview the id the next build would get, or parse an existing one"),
    "status": (cmd_status, "where every build stands, and what is next"),
    "iteration": (cmd_iteration, "start the next iteration of a build: iteration new <slug>"),
    "promote": (cmd_promote, "make a lite build one made of iterations, during scope or design"),
    "phase": (cmd_phase, "advance to a phase, refusing unsigned shortcuts"),
    "next": (cmd_next, "set the immediate next action"),
    "signoff": (cmd_signoff, "record the developer's sign-off of the current phase"),
    "abandon": (cmd_abandon, "stop a build for good: keep its documents, roll back its code"),
    "candidates": (cmd_candidates, "what earlier builds left for the next one to consider"),
    "history": (cmd_history, "earlier builds that changed or wrote about a path or a word"),
    "check": (cmd_check, "validate the bookkeeping and the documents"),
    "evidence": (cmd_evidence, "run a command and quote it verbatim into the phase document"),
    "format": (cmd_format, "bring documents to the current templates' layout"),
    "index": (cmd_index, "regenerate the development index and navigation headers"),
    "project": (cmd_project, "read a fact from the project's own documentation"),
    "git": (cmd_git, "what is waiting to be committed, and the files to keep out; never commits"),
    "resolve": (cmd_resolve, "settle merge conflicts in europa's documents that need no judgement"),
    "hook": (cmd_hook, "install or remove the sign-off gate"),
}


# Old names still run, so older sessions and build documents that cite them keep working.
ALIASES = {"suggest": "git"}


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
        self.fail("usage: europa %s" % line)


def main(argv, out=None):
    out = out or Out()
    if not argv or argv[0] in ("-h", "--help", "help"):
        _help(out)
        return 0 if argv else 2

    name = ALIASES.get(argv[0], argv[0])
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
    out.say("europa <subcommand> [args]")
    out.say("")
    for name in COMMANDS:
        out.say("  %-10s %s" % (name, COMMANDS[name][1]))
