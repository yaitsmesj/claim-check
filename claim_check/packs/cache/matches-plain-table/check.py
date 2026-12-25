import random

from claim_check.core import equal
from claim_check.steps import do, is_miss, whole_number
from claim_check.targets import short


def check(ctx, reset, set, get, delete, advance, miss, count, seed):
    whole_number(ctx, count, "count")
    r = random.Random(seed)
    table, now, steps = {}, 0, []
    do(ctx, reset, step="reset")
    for number in range(count):
        key = r.choice(["a", "b", "c"])
        action = r.choice(["set", "set", "get", "delete", "advance"])
        if action == "set":
            seconds = r.choice([2, 5, 10])
            steps.append(f"set {key} for {seconds}s")
            do(ctx, set, key, number, seconds, step=steps[-1])
            table[key] = (number, now + seconds)
        elif action == "delete":
            steps.append(f"delete {key}")
            do(ctx, delete, key, step=steps[-1])
            table.pop(key, None)
        elif action == "advance":
            seconds = r.choice([1, 3, 6])
            steps.append(f"wait {seconds}s")
            do(ctx, advance, seconds, step=steps[-1])
            now += seconds
        for name in ("a", "b", "c"):
            value, end = table.get(name, (None, now - 1))
            if end == now:
                continue  # exactly at the end of the lifetime both answers are allowed
            ctx.case()
            back = do(ctx, get, name, step=f"getting {name}")
            if not (equal(back, value) if end > now else is_miss(back, miss)):
                wanted = short(value) if end > now else "nothing"
                ctx.fail(f"{name} should hold {wanted} but get returned {short(back)}, after: {'; '.join(steps[-6:])}")
