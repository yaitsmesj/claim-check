from claim_check.core import equal
from claim_check.steps import do
from claim_check.targets import short


def check(ctx, write, read):
    now = {}
    writes = [("a", 1), ("b", 2), ("a", 3), ("a", 4), ("b", 5), ("a", 6), ("b", 0), ("a", "")]
    for key, value in writes:
        ctx.case()
        written = write.call(key, value)
        if written.ok:
            now[key] = value
        elif value != "":  # a store for numbers may refuse empty text; the key then keeps its old value
            ctx.fail(f"writing {short(value)} to {key} ended with {written.describe()}")
        change = f"{short(value)} was {'written to' if written.ok else 'refused for'} {key}"
        for other, wanted in now.items():
            for _ in range(2):  # the first read may fill the cache, the second one uses it
                got = do(ctx, read, other, step=f"reading {other}")
                if not equal(got, wanted):
                    ctx.fail(f"after {change}, reading {other} gave {short(got)}, not {short(wanted)}")
