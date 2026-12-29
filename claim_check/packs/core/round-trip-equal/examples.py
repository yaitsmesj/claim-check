import json

OBJECTS = {"generate": "json-objects", "count": 100, "seed": 1}
RECORDS = {"generate": "text-records", "count": 100, "seed": 1}


def good():
    yield "json", {"write": json.dumps, "read": json.loads, "inputs": OBJECTS}
    yield "text as bytes", {"write": lambda s: s.encode("utf-8"), "read": lambda b: b.decode("utf-8"),
                            "inputs": {"generate": "text", "count": 100, "seed": 1}}


def bugs():
    yield "drops empty fields", {"write": lambda d: json.dumps({k: v for k, v in d.items() if v}),
                                 "read": json.loads, "inputs": OBJECTS}
    yield "numbers become text", {"write": lambda d: json.dumps({k: str(v) for k, v in d.items()}),
                                  "read": json.loads, "inputs": [{"price": 5}]}
    yield "true becomes 1", {"write": lambda d: json.dumps(d), "read": lambda s: json.loads(s.replace("true", "1")),
                             "inputs": [{"paid": True}]}
    yield "loses accents", {"write": lambda s: s.encode("ascii", "replace"), "read": lambda b: b.decode("ascii"),
                            "inputs": ["caf\u00e9"]}
    yield "splits on line breaks", {"write": lambda d: "\n".join(f"{k}={v}" for k, v in d.items()),
                                    "read": lambda s: dict(x.split("=", 1) for x in s.splitlines()),
                                    "inputs": RECORDS}
    yield "changes the input itself", {"write": lambda d: d.pop("id") and json.dumps(d), "read": json.loads,
                                       "inputs": [{"id": 1, "name": "ann"}]}
