from claim_check.packs.cache.support import Cache

NAMES = ("reset", "set", "get")


def good():
    yield "small cache", Cache().args(*NAMES)
    dashes = Cache()
    yield "keys with a prefix", {**dashes.args(*NAMES), "set": lambda k, v, s: dashes.set("app-" + k, v, s),
                                 "get": lambda k: dashes.get("app-" + k)}


def bugs():
    for bug in ["text only", "drops empty"]:
        yield bug, Cache(bug).args(*NAMES)
    broken = Cache()
    yield "returns the last value", {**broken.args("reset", "set"), "get": lambda key: 7}
