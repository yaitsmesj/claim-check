import random

from claim_check.core import equal
from claim_check.steps import do, whole_number
from claim_check.targets import short


def check(ctx, reset, charge, refund, total, count, seed):
    whole_number(ctx, count, "count")
    r = random.Random(seed)
    ledger, done, steps = {"order-1": 0, "order-2": 0}, [], []
    do(ctx, reset, step="reset")
    for number in range(count):
        ctx.case()
        order = r.choice(sorted(ledger))
        kind = r.choice(["charge", "refund", "refund too much", "try again"])
        if kind == "try again" and done:
            target, args = r.choice(done)
            steps.append(f"try again: {args}")
            target.call(*args)
        elif kind == "refund too much":
            args = (order, ledger[order] + r.randrange(1, 50), f"too-much-{number}")
            steps.append(f"refund too much: {args}")
            if refund.call(*args).ok:
                ctx.fail(f"a refund larger than the total was accepted, after: {'; '.join(steps[-5:])}")
        else:
            amount = r.randrange(1, 1000)
            sign, target = 1, charge
            if kind == "refund" and ledger[order]:
                amount, sign, target = r.randrange(1, ledger[order] + 1), -1, refund
            args = (order, amount, f"key-{number}")
            steps.append(f"{'charge' if sign > 0 else 'refund'}: {args}")
            do(ctx, target, *args, step=steps[-1])
            ledger[order] += sign * amount
            done.append((target, args))
        for name, wanted in ledger.items():
            seen = do(ctx, total, name, step="reading the total")
            if not equal(seen, wanted):
                ctx.fail(f"{name} should be {wanted} but is {short(seen)}, after: {'; '.join(steps[-5:])}")
