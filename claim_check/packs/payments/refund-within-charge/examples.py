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
        "no refund limit",
        "forgets earlier refunds",
        "full refund refused",
    ]:
        yield bug, Shop(bug).args(*NAMES)

    trusting = Shop()

    def first_refund_is_free(order, amount, key):
        if order in trusting.given and amount > trusting.total(order):
            raise ValueError("more than was paid")
        trusting.given[order] = trusting.given.get(order, 0) + amount

    yield "the first refund has no limit", {**trusting.args(*NAMES), "refund": first_refund_is_free}
