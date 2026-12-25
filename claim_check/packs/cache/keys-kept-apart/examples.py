from claim_check.packs.cache.support import Cache

NAMES = ("reset", "set", "get")


def good():
    yield "small cache", Cache().args(*NAMES)
    dashes = Cache()
    yield "keys with a prefix", {**dashes.args(*NAMES), "set": lambda k, v, s: dashes.set("app-" + k, v, s),
                                 "get": lambda k: dashes.get("app-" + k)}


def bugs():
    for bug in ["trims keys", "lower case"]:
        yield bug, Cache(bug).args(*NAMES)
    cache = Cache()
    yield "one key for all", {"reset": cache.reset, "set": lambda k, v, s: cache.set("x", v, s), "get": lambda k: cache.get("x")}
