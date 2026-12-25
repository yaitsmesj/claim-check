from claim_check.core import equal
from claim_check.settings import observe
from claim_check.targets import short


def check(ctx, read, name, given_as, default):
    ctx.case()
    seen = observe(read, name, given_as)
    if not seen.ok or not equal(seen.value, default):
        ctx.fail(f"without {name} the result is {seen.describe()}, not {short(default)}")
