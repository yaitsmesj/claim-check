import functools
import os

BASE = {"name": "READ_ONLY", "values": [["1", True], ["0", False]], "default": True,
        "unknown": ["ture", ""], "fallback": True}


def good():
    yield "protected unless 0", {"read": lambda: os.environ.get("READ_ONLY", "1").strip() != "0", **BASE}
    yield "argument", {"read": lambda s: s.get("READ_ONLY", "1") != "0", "given_as": "argument", **BASE}


def bugs():
    yield "value ignored", {"read": lambda: True, **BASE}
    yield "missing means open", {"read": lambda: os.environ.get("READ_ONLY") in ("1", "ture", ""), **BASE}
    yield "typing mistake means open", {"read": lambda: os.environ.get("READ_ONLY", "1") == "1", **BASE}
    yield "remembered", {"read": functools.lru_cache(lambda: os.environ.get("READ_ONLY", "1") != "0"), **BASE}
