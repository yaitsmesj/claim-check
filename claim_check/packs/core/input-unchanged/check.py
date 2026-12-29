import copy

from claim_check.core import equal
from claim_check.targets import CommandTarget, SessionTarget, short


def check(ctx, target, inputs):
    if isinstance(target, (CommandTarget, SessionTarget)):
        ctx.cannot_run("another program only gets a copy of the input, so this works for Python functions only")
    changeable = [v for v in inputs if isinstance(v, (list, dict))]
    if not changeable:
        ctx.cannot_run("inputs needs at least one list or table, because nothing else can be changed")
    for value in changeable:
        ctx.case()
        before, given = copy.deepcopy(value), copy.deepcopy(value)
        result = target.call(given)
        if not result.ok:
            ctx.fail(f"input {short(before)} ended with {result.describe()}")
        if not equal(before, given):
            ctx.fail(f"input {short(before)} was changed to {short(given)}")
