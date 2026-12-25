from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, action, break_it, errors):
    if {"Exception", "BaseException"} & set(errors):
        ctx.cannot_run("errors can't contain Exception, because then every crash would count")
    ctx.case()
    do(ctx, reset, step="reset")
    do(ctx, action, step="the action with a working dependency")
    do(ctx, reset, step="reset")
    do(ctx, break_it, step="breaking the dependency")
    result = action.call()
    if result.ok:
        ctx.fail(f"the dependency failed but the action returned {short(result.value)}")
    if not set(result.errors) & set(errors):
        ctx.fail(f"the action ended with an error that is not in the list: {result.describe()}")
