from claim_check.core import equal
from claim_check.steps import do, is_miss
from claim_check.targets import short

KEYS = ["item", "item:1", "item:12", "other"]


def check(ctx, reset, set, get, delete, miss):
    for gone in KEYS:
        ctx.case()
        do(ctx, reset, step="reset")
        for key in KEYS:
            do(ctx, set, key, f"value of {key}", 1000, step=f"storing {key}")
        do(ctx, delete, gone, step=f"deleting {gone}")
        for key in KEYS:
            back = do(ctx, get, key, step=f"getting {key}")
            if key == gone and not is_miss(back, miss):
                ctx.fail(f"{key} was deleted but get returned {short(back)}")
            if key != gone and not equal(back, f"value of {key}"):
                ctx.fail(f"deleting {gone} changed {key} to {short(back)}")
