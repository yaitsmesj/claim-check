from claim_check.packs.failures.support import Orders

NAMES = ("reset", "action", "break_it", "mend", "state")
EXTRA = {}


def good():
    yield "three tries", {**Orders().args(*NAMES), **EXTRA}
    orders = Orders()

    def once():
        orders._send()
        orders.orders.append("order")

    yield "one try", {**orders.args(*NAMES), "action": once, **EXTRA}


def bugs():
    for bug in ["saves first", "stays closed", "never calls"]:
        yield bug, {**Orders(bug).args(*NAMES), **EXTRA}
