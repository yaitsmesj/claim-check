from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, action, break_it, state):
    ctx.case()
    do(ctx, reset, step="reset")
    start = do(ctx, state, step="reading the state")
    do(ctx, action, step="the action with a working dependency")
    if equal(start, do(ctx, state, step="reading the state")):
        ctx.cannot_run("the action changes nothing that state returns, so there is nothing to compare")
    do(ctx, reset, step="reset")
    do(ctx, break_it, step="breaking the dependency")
    before = do(ctx, state, step="reading the state")
    action.call()
    after = do(ctx, state, step="reading the state")
    if not equal(before, after):
        ctx.fail(f"a failed action changed the state from {short(before)} to {short(after)}")
