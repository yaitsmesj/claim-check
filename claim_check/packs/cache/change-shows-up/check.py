from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, write, read):
    now = {}
    writes = [("a", 1), ("b", 2), ("a", 3), ("a", 4), ("b", 5), ("a", 6), ("b", 0), ("a", "")]
    for key, value in writes:
        ctx.case()
        do(ctx, write, key, value, step=f"writing {short(value)} to {key}")
        now[key] = value
        for other, wanted in now.items():
            for _ in range(2):  # the first read may fill the cache, the second one uses it
                got = do(ctx, read, other, step=f"reading {other}")
                if not equal(got, wanted):
                    ctx.fail(f"after {short(value)} was written to {key}, reading {other} gave {short(got)}, not {short(wanted)}")
