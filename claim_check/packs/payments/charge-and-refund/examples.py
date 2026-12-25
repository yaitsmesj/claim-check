from claim_check.packs.payments.support import Shop

NAMES = ("reset", "charge", "refund", "total", "decline_next")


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
        "remembers the order, not the key",
        "no refund limit",
        "forgets earlier refunds",
        "full refund refused",
        "minus allowed",
        "part of a cent",
        "decline hidden",
        "paid before the answer",
        "retry refunds again",
    ]:
        yield bug, Shop(bug).args(*NAMES)
