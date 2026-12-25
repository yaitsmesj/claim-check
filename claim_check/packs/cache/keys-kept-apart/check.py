from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, reset, set, get, keys):
    if len(keys) < 2 or len(keys) != len({repr(k) for k in keys}):
        ctx.cannot_run("keys needs at least two keys, all different")
    do(ctx, reset, step="reset")
    for number, key in enumerate(keys):
        do(ctx, set, key, f"value {number}", 1000, step=f"storing under {short(key)}")
    for number, key in enumerate(keys):
        ctx.case()
        back = do(ctx, get, key, step=f"getting {short(key)}")
        if not equal(back, f"value {number}"):
            ctx.fail(f"key {short(key)} should hold 'value {number}' but holds {short(back)}")
