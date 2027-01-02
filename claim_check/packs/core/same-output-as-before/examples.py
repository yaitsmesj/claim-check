TEXT = {"generate": "text", "count": 200, "seed": 1}


def old(s):
    return " ".join(s.split())


def new(s):
    words = []
    for word in s.split():
        words.append(word)
    return " ".join(words)


def good():
    yield "rewritten", {"before": old, "after": new, "inputs": TEXT}
    yield "same error", {"before": int, "after": lambda s: int(s), "inputs": TEXT}


def always_raises(value):
    raise RuntimeError("nothing works")


def bugs():
    yield "only handles spaces", {"before": old, "after": lambda s: " ".join(p for p in s.split(" ") if p), "inputs": TEXT}
    yield "error became none", {"before": int, "after": lambda s: int(s) if s.isdigit() else None, "inputs": TEXT}
    yield "whole number became decimal", {"before": lambda n: n * 2, "after": lambda n: n * 2.0, "inputs": [1, 2]}
    yield "both change the list itself", {"before": lambda v: v.sort() or v, "after": lambda v: v.reverse() or v,
                                          "inputs": [[1, 2, 3]]}
    yield "always raises the same error", {"before": always_raises, "after": always_raises, "inputs": [1, 2, 3]}
