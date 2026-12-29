"""Helpers for checks that take several steps."""
from __future__ import annotations

import copy

from claim_check.targets import Target


def do(ctx, target: Target, *args, step: str):
    """Call a target that has to succeed at this step, and return its value."""
    result = target.call(*args)
    if not result.ok:
        ctx.fail(f"{step} ended with {result.describe()}")
    return copy.deepcopy(result.value)


def last(steps: list[str], count: int = 5) -> str:
    """The newest steps for a message. Says so when older ones are left out, because the cause can be among those."""
    if len(steps) <= count:
        return "; ".join(steps)
    return f"{'; '.join(steps[-count:])} (the last {count} of {len(steps)} steps; the cause can be in an earlier one)"


# What a mistake in an adapter looks like, such as a wrong name. Code that refuses something rarely ends like this.
MISTAKES = {"NameError", "AttributeError", "ImportError", "ReferenceError", "SyntaxError"}


def stop_if_broken(ctx, results) -> None:
    """When every call ended the way a mistake in the adapter does, that is no answer, and not a refusal."""
    if results and all(MISTAKES.intersection(r.errors) for r in results):
        ctx.cannot_run(f"every call ended with {results[0].describe()}; is the adapter right?")


def whole_number(ctx, value, name: str, least: int = 1) -> int:
    if type(value) is not int or value < least:
        ctx.cannot_run(f"{name} must be a whole number of at least {least}")
    return value


def is_miss(outcome_value, miss) -> bool:
    """'<none>' in a claims file stands for None, which TOML can't write."""
    return outcome_value is None if miss == "<none>" else outcome_value == miss
