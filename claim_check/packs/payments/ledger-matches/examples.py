from claim_check.packs.payments.support import Shop

NAMES = ("reset", "charge", "refund", "total")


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
        "retry charges again",
        "retry refunds again",
        "forgets earlier refunds",
    ]:
        yield bug, Shop(bug).args(*NAMES)
