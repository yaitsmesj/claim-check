from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, write, read):
    now = {}
    for number, key in enumerate(["a", "b", "a", "a", "b", "a"], 1):
        ctx.case()
        do(ctx, write, key, number, step=f"writing {number} to {key}")
        now[key] = number
        for other, wanted in now.items():
            for _ in range(2):  # the first read may fill the cache, the second one uses it
                got = do(ctx, read, other, step=f"reading {other}")
                if not equal(got, wanted):
                    ctx.fail(f"after {number} was written to {key}, reading {other} gave {short(got)}, not {wanted}")
