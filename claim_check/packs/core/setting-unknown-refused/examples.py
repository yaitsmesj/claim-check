import os

BASE = {"name": "READ_ONLY", "unknown": ["treu", "", "2"], "fallback": True}


def strict():
    return {"1": True, "0": False}[os.environ["READ_ONLY"]]


def good():
    yield "error", {"read": strict, **BASE}
    yield "stays protected", {"read": lambda: os.environ["READ_ONLY"] != "0", **BASE}


def bugs():
    yield "typing mistake removes protection", {"read": lambda: os.environ["READ_ONLY"] == "1", **BASE}
    yield "empty removes protection", {"read": lambda: bool(os.environ["READ_ONLY"]), **BASE}
    yield "raw value returned", {"read": lambda: os.environ["READ_ONLY"], **BASE}
