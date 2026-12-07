"""hook --install | --uninstall | --status -- register the gate as a Stop hook.

Installed once in the user's settings, because the point is to work in every project.
"""

import json
import os

SETTINGS = os.path.expanduser("~/.claude/settings.json")
GATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "hooks", "gate.py")


def run(args, out):
    command = "python3 %s" % os.path.normpath(GATE)
    if "--uninstall" in args:
        return _uninstall(command, out)
    if "--status" in args or not args:
        return _status(command, out)
    if "--install" not in args:
        out.usage("hook --install | --uninstall | --status")
        return 2
    return _install(command, out)


def _load():
    if not os.path.exists(SETTINGS):
        return {}
    with open(SETTINGS, encoding="utf-8") as fh:
        return json.load(fh)


def _save(settings):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    with open(SETTINGS, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2)
        fh.write("\n")


def _entries(settings):
    return settings.setdefault("hooks", {}).setdefault("Stop", [])


def _installed(settings, command):
    for group in settings.get("hooks", {}).get("Stop", []):
        for hook in group.get("hooks", []):
            if hook.get("command") == command:
                return True
    return False


def _install(command, out):
    settings = _load()
    if _installed(settings, command):
        out.say("already installed")
        return 0
    _entries(settings).append({"hooks": [{"type": "command", "command": command}]})
    _save(settings)
    out.say("installed the gate as a Stop hook in %s" % SETTINGS)
    out.say("it exits silently in any repo with no builds, and PIPELINE_GATE=off disables it")
    return 0


def _uninstall(command, out):
    settings = _load()
    if not _installed(settings, command):
        out.say("not installed")
        return 0
    groups = []
    for group in settings["hooks"]["Stop"]:
        group["hooks"] = [h for h in group.get("hooks", []) if h.get("command") != command]
        if group["hooks"]:
            groups.append(group)
    settings["hooks"]["Stop"] = groups
    if not groups:
        del settings["hooks"]["Stop"]
    if not settings["hooks"]:
        del settings["hooks"]
    _save(settings)
    out.say("removed the gate hook from %s" % SETTINGS)
    return 0


def _status(command, out):
    installed = _installed(_load(), command)
    out.say("gate hook: %s" % ("installed" if installed else "not installed"))
    out.say("gate script: %s" % os.path.normpath(GATE))
    if os.environ.get("PIPELINE_GATE") == "off":
        out.say("PIPELINE_GATE=off is set, so the gate would not block")
    return 0
