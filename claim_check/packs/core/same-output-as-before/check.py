import copy

from claim_check.core import equal
from claim_check.steps import stop_if_broken
from claim_check.targets import short


def check(ctx, before, after, inputs):
    results = []
    for value in inputs:
        ctx.case()
        # Each gets its own input, or two functions that change it in place would always agree.
        old, new = (target.call(copy.deepcopy(value)) for target in (before, after))
        results += [old, new]
        if old.ok != new.ok or old.errors[:1] != new.errors[:1] or not equal(old.value, new.value):
            ctx.fail(f"input {short(value)}: before {old.describe()}, after {new.describe()}")
    stop_if_broken(ctx, results)
