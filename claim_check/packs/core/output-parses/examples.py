import json
from xml.sax.saxutils import escape

RECORDS = {"generate": "text-records", "count": 100, "seed": 1}


def good():
    yield "json", {"target": json.dumps, "inputs": RECORDS, "format": "json"}
    yield "xml", {"target": lambda s: f"<a>{escape(s)}</a>", "inputs": ["a<b", "x & y", ""], "format": "xml"}
    yield "toml", {"target": lambda d: "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in d.items()),
                   "inputs": RECORDS, "format": "toml"}


def bugs():
    yield "quotes not escaped", {"target": lambda d: "{" + ",".join(f'"{k}":"{v}"' for k, v in d.items()) + "}",
                                 "inputs": RECORDS, "format": "json"}
    yield "NaN in json", {"target": json.dumps, "inputs": [float("nan")], "format": "json"}
    yield "tag not escaped", {"target": lambda s: f"<a>{s}</a>", "inputs": ["a<b"], "format": "xml"}
    yield "python instead of json", {"target": str, "inputs": RECORDS, "format": "json"}
    yield "empty output", {"target": lambda d: "", "inputs": RECORDS, "format": "json"}
