import os

YES_NO = {"name": "READ_ONLY", "values": [["1", True], ["true", True], ["0", False]]}


def good():
    yield "environment", {"read": lambda: os.environ.get("READ_ONLY") in ("1", "true"), **YES_NO}
    yield "argument", {"read": lambda s: s["READ_ONLY"] in ("1", "true"), "given_as": "argument", **YES_NO}


def bugs():
    yield "ignored", {"read": lambda: True, **YES_NO}
    yield "other name", {"read": lambda: os.environ.get("READONLY") in ("1", "true"), **YES_NO}
    yield "one spelling forgotten", {"read": lambda: os.environ.get("READ_ONLY") == "1", **YES_NO}
    yield "text instead of true", {"read": lambda: os.environ.get("READ_ONLY"), **YES_NO}
