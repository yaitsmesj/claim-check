from claim_check.core import equal
from claim_check.settings import observe
from claim_check.steps import stop_if_broken
from claim_check.targets import short


def check(ctx, read, name, given_as, unknown, fallback):
    results = []
    for value in unknown:
        ctx.case()
        seen = observe(read, name, given_as, value)
        results.append(seen)
        if seen.ok and not equal(seen.value, fallback):
            ctx.fail(f"{name} = {short(value)} gave {short(seen.value)} instead of an error or {short(fallback)}")
    stop_if_broken(ctx, results)
