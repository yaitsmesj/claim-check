from claim_check.targets import short

TOO_WIDE = {"Exception", "BaseException"}


def check(ctx, target, inputs, allowed):
    if TOO_WIDE & set(allowed):
        ctx.cannot_run("allowed can't contain Exception, because then every error would pass")
    for value in inputs:
        ctx.case()
        result = target.call(value)
        if not result.ok and not set(result.errors) & set(allowed):
            ctx.fail(f"input {short(value)} ended with {result.describe()}")
