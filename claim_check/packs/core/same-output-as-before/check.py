import copy

from claim_check.core import equal
from claim_check.steps import stop_if_broken
from claim_check.targets import short


def check(ctx, before, after, inputs):
    results = []
    saw_value = False
    for value in inputs:
        ctx.case()
        # Each gets its own input, or two functions that change it in place would always agree.
        old, new = (target.call(copy.deepcopy(value)) for target in (before, after))
        results += [old, new]
        if old.ok or new.ok:
            saw_value = True
        if old.ok != new.ok or old.errors[:1] != new.errors[:1] or not equal(old.value, new.value):
            ctx.fail(f"input {short(value)}: before {old.describe()}, after {new.describe()}")
    stop_if_broken(ctx, results)
    # Two matching errors are equal outcomes, but if nothing returned a value the claim proved nothing.
    if results and not saw_value:
        ctx.cannot_run("no input gave a value on either side")
