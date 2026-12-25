from claim_check.packs.failures.support import Orders

NAMES = ("reset", "action", "break_it", "attempts")
EXTRA = {"limit": 3}


def good():
    yield "three tries", {**Orders().args(*NAMES), **EXTRA}
    orders = Orders()

    def once():
        orders._send()
        orders.orders.append("order")

    yield "one try", {**orders.args(*NAMES), "action": once, **EXTRA}


def bugs():
    for bug in ["tries far too often", "never calls"]:
        yield bug, {**Orders(bug).args(*NAMES), **EXTRA}
    yield "one try too many", {**Orders().args(*NAMES), "limit": 2}
