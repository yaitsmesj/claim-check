import copy

from claim_check.core import equal
from claim_check.targets import short


def check(ctx, action, state, reset):
    def do(target, what):
        result = target.call()
        if not result.ok:
            ctx.fail(f"{what} ended with {result.describe()}")
        return copy.deepcopy(result.value)

    ctx.case()
    do(reset, "reset")
    start = do(state, "reading the state")
    do(action, "the first run")
    once = do(state, "reading the state")
    if equal(start, once):
        ctx.cannot_run("the first run changed nothing that state returns, so there is nothing to compare")
    do(action, "the second run")
    twice = do(state, "reading the state")
    if not equal(once, twice):
        ctx.fail(f"after one run: {short(once)}; after two runs: {short(twice)}")
