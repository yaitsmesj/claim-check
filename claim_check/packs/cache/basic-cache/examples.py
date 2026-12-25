from claim_check.packs.cache.support import Cache

NAMES = ("reset", "set", "get", "delete", "advance")


def good():
    yield "small cache", Cache().args(*NAMES)
    dashes = Cache()
    yield "keys with a prefix", {**dashes.args(*NAMES), "set": lambda k, v, s: dashes.set("app-" + k, v, s),
                                 "get": lambda k: dashes.get("app-" + k),
                                 "delete": lambda k: dashes.delete("app-" + k)}


def bugs():
    for bug in ["text only", "never expires", "milliseconds", "trims keys", "lower case", "delete ignored", "deletes by prefix", "keeps first lifetime"]:
        yield bug, Cache(bug).args(*NAMES)
