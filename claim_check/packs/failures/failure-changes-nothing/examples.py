from claim_check.packs.failures.support import Orders

NAMES = ("reset", "action", "break_it", "state")
EXTRA = {}


def good():
    yield "three tries", {**Orders().args(*NAMES), **EXTRA}
    orders = Orders()

    def once():
        orders._send()
        orders.orders.append("order")

    yield "one try", {**orders.args(*NAMES), "action": once, **EXTRA}


def bugs():
    for bug in ["saves first", "never calls"]:
        yield bug, {**Orders(bug).args(*NAMES), **EXTRA}
    orders = Orders()

    def notes_the_failure():
        if orders.down:
            orders.orders.append("half an order")
        orders.action()

    yield "leaves half an order", {**orders.args(*NAMES), "action": notes_the_failure}
