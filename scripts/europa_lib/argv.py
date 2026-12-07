"""Valued flags (--title "…", --build <name>) in a subcommand's arguments."""


def value(args, name):
    """The value after the first name, or None."""
    found = values(args, name)
    return found[0] if found else None


def values(args, name):
    """Every value given with name."""
    return [args[i + 1] for i, a in enumerate(args) if a == name and i + 1 < len(args)]


def without(args, name):
    """args with the first name and its value taken out, so the value is not read as a build."""
    if name not in args:
        return args
    i = args.index(name)
    return args[:i] + args[i + 2:]
