from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, charge, total, amounts):
    do(ctx, reset, step="reset")
    do(ctx, charge, "control", 500, "control", step="a charge of 500")
    for number, amount in enumerate(amounts):
        ctx.case()
        order = f"order-{number}"
        result = charge.call(order, amount, f"key-{number}")
        if result.ok:
            ctx.fail(f"a charge of {short(amount)} was accepted")
        seen = do(ctx, total, order, step="reading the total")
        if not equal(seen, 0):
            ctx.fail(f"a refused charge of {short(amount)} left a total of {short(seen)}")
