"""The two banners: a gate waiting for the developer, and a gate passed.

A gate is the developer's decision, and the one moment in a step that must not be skimmed. Both
banners have one shape everywhere -- check, signoff, the hook -- so the developer learns to see
them, and the agent quotes them verbatim instead of folding them into prose.
"""

from . import model


def needed(out, where, step):
    out.banner("🚦  SIGN-OFF NEEDED: %s · %s" % (where, model.PHASE_TITLES[step]), [
        "You're approving: %s" % model.DELIVERABLES[step],
        "Check before you say yes: %s" % model.GATES[step],
        'To sign off, say "signed off". To change something, say what.',
    ])


def passed(out, where, step, signer, commit, then):
    lines = ["Signed off by %s%s" % (signer, " at %s" % commit[:7] if commit else "")]
    lines += then
    out.banner("✅  SIGNED OFF: %s · %s" % (where, model.PHASE_TITLES[step]), lines)


def next_line(step):
    """What to type next, and on which model: a step boundary is a session boundary."""
    return "Next: %s on %s, in a fresh session (claude --model %s)" % (
        model.SKILLS[step], model.PHASE_MODELS[step].capitalize(), model.PHASE_MODELS[step])
