"""Shared by the intents about settings."""
from claim_check.targets import Outcome, Target

MISSING = object()


def observe(read: Target, name: str, given_as: str, value=MISSING) -> Outcome:
    """Call the target with one setting set to a value, or missing."""
    if given_as == "argument":
        return read.call({} if value is MISSING else {name: value})
    return read.call(env={name: None if value is MISSING else str(value)})


def need_two_results(ctx, values) -> None:
    from claim_check.core import equal

    if any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in values):
        ctx.cannot_run("write values as pairs: [[value, result], ...]")
    if not values or all(equal(p[1], values[0][1]) for p in values):
        ctx.cannot_run("values need at least two different results, or ignoring the setting would pass")
