import functools
import os

BASE = {"name": "MODE", "values": [["dark", "#000"], ["light", "#fff"]]}
COLOURS = dict(BASE["values"])


def good():
    yield "read each time", {"read": lambda: COLOURS[os.environ["MODE"]], **BASE}
    yield "argument", {"read": lambda s: COLOURS[s["MODE"]], "given_as": "argument", **BASE}


def bugs():
    yield "remembered", {"read": functools.lru_cache(lambda: COLOURS[os.environ["MODE"]]), **BASE}
    seen = []

    def sticky():
        seen.append(os.environ["MODE"])
        return COLOURS["light" if "light" in seen else "dark"]

    yield "never goes back", {"read": sticky, **BASE}
    yield "ignored", {"read": lambda: "#000", **BASE}
