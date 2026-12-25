from claim_check.targets import short


def check(ctx, target, refused, accepted, errors):
    if not refused or not accepted:
        ctx.cannot_run("both lists need at least one input")
    if {"Exception", "BaseException"} & set(errors):
        ctx.cannot_run("errors can't contain Exception, because a crash would count as a refusal")
    for value in refused:
        ctx.case()
        result = target.call(value)
        if result.ok:
            ctx.fail(f"{short(value)} was accepted and returned {short(result.value)}")
        if not set(result.errors) & set(errors):
            ctx.fail(f"{short(value)} ended with an error that is not in the list: {result.describe()}")
    for value in accepted:
        ctx.case()
        result = target.call(value)
        if not result.ok:
            ctx.fail(f"{short(value)} was refused: {result.describe()}")
