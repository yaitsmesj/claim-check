import copy

from claim_check.core import equal
from claim_check.targets import short


def check(ctx, target, items, queries, keep):
    kept = dropped = 0
    for query in queries:
        ctx.case()
        wanted = []
        for item in items:
            answer = keep.call(copy.deepcopy(item), query)
            if not answer.ok or type(answer.value) is not bool:
                ctx.cannot_run(f"keep must return true or false, not {answer.describe()}")
            if answer.value:
                wanted.append(item)
        kept, dropped = kept + len(wanted), dropped + len(items) - len(wanted)
        result = target.call(copy.deepcopy(items), query)
        if not result.ok:
            ctx.fail(f"query {short(query)} ended with {result.describe()}")
        if not isinstance(result.value, (list, tuple)):
            ctx.fail(f"query {short(query)} returned {short(result.value)}, which is not a list")
        left = list(result.value)
        for item in wanted:
            place = next((i for i, other in enumerate(left) if equal(other, item)), None)
            if place is None:
                ctx.fail(f"query {short(query)} left out {short(item)}")
            left.pop(place)
        if left:
            ctx.fail(f"query {short(query)} also returned {short(left[0])}")
    if not kept or not dropped:
        ctx.cannot_run("the queries need at least one item that is kept and one that is not")
