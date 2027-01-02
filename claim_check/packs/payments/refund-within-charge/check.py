from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, charge, refund, total):
    for first, second, allowed in [(300, 200, True), (300, 201, False), (500, 1, False)]:
        ctx.case()
        do(ctx, reset, step="reset")
        do(ctx, charge, "order-1", 500, "charge", step="the charge")
        do(ctx, refund, "order-1", first, "refund-1", step=f"a refund of {first} from 500")
        result = refund.call("order-1", second, "refund-2")
        if result.ok != allowed:
            ctx.fail(f"after a refund of {first} from 500, a refund of {second} was "
                     f"{'accepted' if result.ok else 'refused: ' + result.describe()}")
        left = do(ctx, total, "order-1", step="reading the total")
        wanted = 500 - first - (second if allowed else 0)
        if not equal(left, wanted):
            ctx.fail(f"after refunds of {first} and {second} from 500 the total is {short(left)}, not {wanted}")
    ctx.case()
    do(ctx, reset, step="reset")
    do(ctx, charge, "order-1", 500, "charge", step="the charge")
    result = refund.call("order-1", 900, "refund-1")
    if result.ok:
        ctx.fail("a first refund of 900 from 500 was accepted")
    left = do(ctx, total, "order-1", step="reading the total")
    if not equal(left, 500):
        ctx.fail(f"after a refused first refund of 900 from 500 the total is {short(left)}, not 500")
