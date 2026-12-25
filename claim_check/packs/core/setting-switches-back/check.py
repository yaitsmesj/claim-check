from claim_check.core import equal
from claim_check.settings import need_two_results, observe
from claim_check.targets import short


def check(ctx, read, name, given_as, values):
    need_two_results(ctx, values)
    steps = list(values) + list(values)[-2::-1]
    for value, wanted in steps:
        ctx.case()
        seen = observe(read, name, given_as, value)
        if not seen.ok or not equal(seen.value, wanted):
            ctx.fail(f"after switching to {name} = {short(value)} the result is {seen.describe()}, not {short(wanted)}")
