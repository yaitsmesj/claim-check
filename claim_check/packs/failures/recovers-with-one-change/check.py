from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, action, break_it, mend, state):
    ctx.case()
    do(ctx, reset, step="reset")
    start = do(ctx, state, step="reading the state")
    do(ctx, action, step="the action with a working dependency")
    wanted = do(ctx, state, step="reading the state")
    if equal(start, wanted):
        ctx.cannot_run("the action changes nothing that state returns, so there is nothing to compare")
    do(ctx, reset, step="reset")
    do(ctx, break_it, step="breaking the dependency")
    action.call()
    do(ctx, mend, step="mending the dependency")
    do(ctx, action, step="the action after mending")
    seen = do(ctx, state, step="reading the state")
    if not equal(seen, wanted):
        ctx.fail(f"without a failure the state is {short(wanted)}; after a failure and a new try it is {short(seen)}")
