from claim_check.packs.payments.support import Shop

NAMES = ("reset", "charge", "total")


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
        "minus allowed",
        "part of a cent",
    ]:
        yield bug, Shop(bug).args(*NAMES)
    shop = Shop()

    def adds_first(order, amount, key):
        shop.taken[order] = amount if isinstance(amount, int) else 0
        if amount != 500:
            raise ValueError("refused too late")

    yield "adds first and refuses later", {**shop.args("reset", "total"), "charge": adds_first}
