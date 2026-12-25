from claim_check.packs.payments.support import Shop

NAMES = ("reset", "charge", "decline_next", "total")


def good():
    yield "small shop", Shop().args(*NAMES)
    shop = Shop()

    def refuses_retry(order, amount, key):
        if ("charge", key) in shop.seen:
            raise RuntimeError("already done")
        shop.charge(order, amount, key)

    yield "a retry ends with an error", {**shop.args(*NAMES), "charge": refuses_retry}


def bugs():
    for bug in [
        "decline hidden",
        "paid before the answer",
    ]:
        yield bug, Shop(bug).args(*NAMES)
    shop = Shop()

    def stuck(order, amount, key):
        if shop.decline:
            raise RuntimeError("declined")
        shop.charge(order, amount, key)

    yield "stays declined", {**shop.args("reset", "decline_next", "total"), "charge": stuck}
