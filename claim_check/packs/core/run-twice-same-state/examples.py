class Shop:
    def __init__(self, guard=True, fail_second=False):
        self.guard, self.fail_second = guard, fail_second
        self.reset()

    def reset(self):
        self.charges = []
        self.log = 0

    def pay(self):
        self.log += 1
        if self.fail_second and self.charges:
            raise RuntimeError("already paid")
        if not (self.guard and "order-1" in self.charges):
            self.charges.append("order-1")

    def state(self):
        return self.charges


def args(shop):
    return {"action": shop.pay, "state": shop.state, "reset": shop.reset}


def good():
    yield "guarded payment", args(Shop())
    tags = set()
    yield "set", {"action": lambda: tags.add("x"), "state": lambda: sorted(tags), "reset": tags.clear}


def bugs():
    yield "charges twice", args(Shop(guard=False))
    yield "second run crashes", args(Shop(fail_second=True))
    total = {"n": 0}
    yield "counter goes up", {"action": lambda: total.update(n=total["n"] + 1), "state": lambda: total,
                              "reset": lambda: total.update(n=0)}
