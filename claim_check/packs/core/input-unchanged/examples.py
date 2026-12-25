INPUTS = {"inputs": [[3, 1, 2], {"b": 1, "a": [2, 1]}, []]}


def good():
    yield "sorts a copy", {"target": lambda v: sorted(v), **INPUTS}
    yield "only counts", {"target": len, **INPUTS}


def _sort_in_place(value):
    if isinstance(value, list):
        value.sort()
    return value


def _add_default(value):
    if isinstance(value, dict):
        value.setdefault("c", 0)
    return value


def _sort_inside(value):
    if isinstance(value, dict):
        value["a"].sort()
    return value


def bugs():
    yield "sorts the list it was given", {"target": _sort_in_place, **INPUTS}
    yield "adds a default to the table it was given", {"target": _add_default, **INPUTS}
    yield "changes a list inside the table", {"target": _sort_inside, **INPUTS}
