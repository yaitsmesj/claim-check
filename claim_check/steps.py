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


def whole_number(ctx, value, name: str, least: int = 1) -> int:
    if type(value) is not int or value < least:
        ctx.cannot_run(f"{name} must be a whole number of at least {least}")
    return value


def is_miss(outcome_value, miss) -> bool:
    """'<none>' in a claims file stands for None, which TOML can't write."""
    return outcome_value is None if miss == "<none>" else outcome_value == miss
