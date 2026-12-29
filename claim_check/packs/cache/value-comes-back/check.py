import copy

from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, set, get, inputs):
    do(ctx, reset, step="reset")
    for number, value in enumerate(inputs):
        if value is None:
            continue  # None usually means "nothing stored", so it can't be told apart
        ctx.case()
        do(ctx, set, f"key-{number}", copy.deepcopy(value), 1000, step=f"storing {short(value)}")
        back = do(ctx, get, f"key-{number}", step=f"getting {short(value)}")
        if not equal(back, value):
            ctx.fail(f"{short(value)} came back as {short(back)}")
