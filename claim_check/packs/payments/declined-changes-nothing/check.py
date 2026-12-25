from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, charge, decline_next, total):
    ctx.case()
    do(ctx, reset, step="reset")
    do(ctx, decline_next, step="asking for a decline")
    result = charge.call("order-1", 500, "key-1")
    if result.ok:
        ctx.fail(f"a declined charge returned {short(result.value)} instead of an error")
    seen = do(ctx, total, "order-1", step="reading the total")
    if not equal(seen, 0):
        ctx.fail(f"after a declined charge the total is {short(seen)}")
    do(ctx, charge, "order-1", 500, "key-2", step="the next charge")
    seen = do(ctx, total, "order-1", step="reading the total")
    if not equal(seen, 500):
        ctx.fail(f"after a decline and then a charge of 500 the total is {short(seen)}")
