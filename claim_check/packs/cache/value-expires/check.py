from claim_check.core import equal
from claim_check.steps import do, is_miss, whole_number
from claim_check.targets import short


def check(ctx, reset, set, get, advance, miss, seconds):
    whole_number(ctx, seconds, "seconds", least=2)
    do(ctx, reset, step="reset")
    ctx.case()
    do(ctx, set, "key", "stored", seconds, step="storing")
    do(ctx, advance, seconds - 1, step="moving the clock")
    early = do(ctx, get, "key", step="getting")
    if not equal(early, "stored"):
        ctx.fail(f"after {seconds - 1} of {seconds} seconds get returned {short(early)}")
    do(ctx, advance, 2, step="moving the clock")
    late = do(ctx, get, "key", step="getting")
    if not is_miss(late, miss):
        ctx.fail(f"after {seconds + 1} seconds a value with a lifetime of {seconds} was still there: {short(late)}")
    ctx.case()
    do(ctx, set, "again", "stored", seconds, step="storing")
    do(ctx, advance, 1, step="moving the clock")
    do(ctx, set, "again", "stored", seconds, step="storing again")
    do(ctx, advance, seconds - 1, step="moving the clock")
    renewed = do(ctx, get, "again", step="getting")
    if not equal(renewed, "stored"):
        ctx.fail(f"{seconds - 1} of {seconds} seconds after storing a value again get returned {short(renewed)}")
