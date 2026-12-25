from claim_check.packs.failures.support import Orders

NAMES = ("reset", "action", "break_it", "mend", "state", "attempts")
EXTRA = {"errors": ["ConnectionError"], "limit": 3}


def good():
    yield "three tries", {**Orders().args(*NAMES), **EXTRA}
    orders = Orders()

    def once():
        orders._send()
        orders.orders.append("order")

    yield "one try", {**orders.args(*NAMES), "action": once, **EXTRA}


def bugs():
    for bug in ["hides the error", "unplanned error", "never calls", "saves first", "tries far too often", "stays closed"]:
        yield bug, {**Orders(bug).args(*NAMES), **EXTRA}
