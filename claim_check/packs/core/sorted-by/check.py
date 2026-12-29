import copy

from claim_check.core import equal
from claim_check.targets import short


def check(ctx, target, lists, key, order):
    moved = False
    for items in lists:
        ctx.case()
        result = target.call(copy.deepcopy(items))
        if not result.ok:
            ctx.fail(f"{short(items)} ended with {result.describe()}")
        if not isinstance(result.value, (list, tuple)):
            ctx.fail(f"{short(items)} returned {short(result.value)}, which is not a list")
        left = list(items)
        for item in result.value:
            place = next((i for i, other in enumerate(left) if equal(other, item)), None)
            if place is None:
                ctx.fail(f"{short(items)} came back with {short(item)}, which is not in it or was there fewer times")
            left.pop(place)
        if left:
            ctx.fail(f"{short(items)} came back without {short(left[0])}")
        keys = [item[key] if key else item for item in result.value]
        for a, b in zip(keys, keys[1:]):
            if (a > b) if order == "rising" else (a < b):
                ctx.fail(f"{short(a)} came before {short(b)}")
        moved = moved or not equal(list(items), list(result.value))
    if not moved:
        ctx.cannot_run("every list was already in order, so nothing had to be sorted")
