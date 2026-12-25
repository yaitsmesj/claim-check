from claim_check.steps import do, whole_number
from claim_check.targets import short


def check(ctx, reset, action, break_it, attempts, limit):
    whole_number(ctx, limit, "limit")
    ctx.case()
    do(ctx, reset, step="reset")
    do(ctx, break_it, step="breaking the dependency")
    action.call()
    seen = do(ctx, attempts, step="counting the attempts")
    if type(seen) is not int or not 1 <= seen <= limit:
        ctx.fail(f"one action led to {short(seen)} attempts, not 1 to {limit}")
