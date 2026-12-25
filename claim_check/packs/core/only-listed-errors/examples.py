import json

TEXT = {"generate": "text", "count": 200, "seed": 1}


def first_word(s):
    return s.split()[0]


def good():
    yield "json parser", {"target": json.loads, "inputs": TEXT, "allowed": ["ValueError"]}
    yield "never fails", {"target": str.upper, "inputs": TEXT}


def bugs():
    yield "empty text crashes", {"target": first_word, "inputs": TEXT}
    yield "wrong error type", {"target": lambda s: {}[s], "inputs": TEXT, "allowed": ["ValueError"]}
    yield "large numbers crash", {"target": lambda n: n.to_bytes(4, "big", signed=True),
                                  "inputs": {"generate": "integers", "count": 50, "seed": 1}}
    yield "exits the program", {"target": lambda s: exit(3), "inputs": ["x"], "allowed": ["ValueError"]}
