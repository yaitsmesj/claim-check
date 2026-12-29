LISTS = {"lists": [[{"n": 10}, {"n": 9}, {"n": 100}], [{"n": 2, "a": 1}, {"n": 2, "a": 2}, {"n": 1}], []], "key": "n"}


def good():
    yield "rising", {"target": lambda v: sorted(v, key=lambda i: i["n"]), **LISTS}
    yield "falling", {"target": lambda v: sorted(v, key=lambda i: -i["n"]), **LISTS, "order": "falling"}


def bugs():
    yield "numbers sorted as text", {"target": lambda v: sorted(v, key=lambda i: str(i["n"])), **LISTS}
    yield "equal keys lost", {"target": lambda v: [i for _, i in sorted({i["n"]: i for i in v}.items())], **LISTS}
    yield "wrong way round", {"target": lambda v: sorted(v, key=lambda i: -i["n"]), **LISTS}
    yield "changes the items", {"target": lambda v: sorted((i for i in v if i.pop("a", 1)), key=lambda i: i["n"]), **LISTS}
