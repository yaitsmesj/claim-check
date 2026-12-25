from claim_check.core import equal
from claim_check.targets import short


def check(ctx, write, read, inputs):
    for value in inputs:
        ctx.case()
        stored = write.call(value)
        if not stored.ok:
            ctx.fail(f"writing {short(value)} ended with {stored.describe()}")
        back = read.call(stored.value)
        if not back.ok:
            ctx.fail(f"reading back {short(value)} ended with {back.describe()}")
        if not equal(back.value, value):
            ctx.fail(f"{short(value)} came back as {short(back.value)}")
