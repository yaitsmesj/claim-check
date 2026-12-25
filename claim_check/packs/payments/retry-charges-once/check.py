from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, charge, total):
    ctx.case()
    do(ctx, reset, step="reset")
    do(ctx, charge, "order-1", 500, "key-1", step="the charge")
    # A retry may return the first answer again or an error. Only the money counts.
    charge.call("order-1", 500, "key-1")
    seen = do(ctx, total, "order-1", step="reading the total")
    if not equal(seen, 500):
        ctx.fail(f"after a charge of 500 and one retry the total is {short(seen)}")
    do(ctx, charge, "order-1", 200, "key-2", step="a charge with another request key")
    seen = do(ctx, total, "order-1", step="reading the total")
    if not equal(seen, 700):
        ctx.fail(f"a second charge of 200 with another request key made the total {short(seen)}, not 700")
