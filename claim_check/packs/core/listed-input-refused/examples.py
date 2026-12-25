LISTS = {"refused": [0, -1, 101], "accepted": [1, 50, 100], "errors": ["ValueError"]}


def percent(n):
    if not 1 <= n <= 100:
        raise ValueError("must be from 1 to 100")
    return n


def off_by_one(n):
    if not 1 <= n < 100:
        raise ValueError("must be from 1 to 100")
    return n


def refuse_all(n):
    raise ValueError("no")


def good():
    yield "range check", {"target": percent, **LISTS}
    yield "known names", {"target": {"a": 1}.__getitem__, "refused": ["b"], "accepted": ["a"], "errors": ["KeyError"]}


def bugs():
    yield "accepts everything", {"target": lambda n: n, **LISTS}
    yield "refuses everything", {"target": refuse_all, **LISTS}
    yield "wrong at the edge", {"target": off_by_one, **LISTS}
    yield "crash instead of a refusal", {"target": lambda n: percent(n) if n else 1 / n, **LISTS}
