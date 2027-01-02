from claim_check.packs.cache.support import Cache

NAMES = ("reset", "set", "get", "advance")


def good():
    yield "small cache", Cache().args(*NAMES)
    dashes = Cache()
    yield "keys with a prefix", {**dashes.args(*NAMES), "set": lambda k, v, s: dashes.set("app-" + k, v, s),
                                 "get": lambda k: dashes.get("app-" + k)}


def bugs():
    for bug in ["never expires", "milliseconds"]:
        yield bug, Cache(bug).args(*NAMES)
    cache = Cache()
    yield "expires at once", {**cache.args("reset", "get", "advance"), "set": lambda k, v, s: cache.set(k, v, 0)}
    yield "storing again keeps the old end time", Cache("keeps first lifetime").args(*NAMES)
