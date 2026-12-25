import re

from claim_check.targets import short


def check(ctx, target, inputs):
    for title in inputs:
        ctx.case()
        result = target.call(title)
        if not result.ok:
            ctx.fail(f"title {short(title)} ended with {result.describe()}")
        if not isinstance(result.value, str) or not re.fullmatch(r"[a-z0-9-]+", result.value):
            ctx.fail(f"title {short(title)} gave {short(result.value)}")
