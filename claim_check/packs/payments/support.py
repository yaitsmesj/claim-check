"""A pretend payment system with switches for planting bugs. Used by the examples in this pack."""


class Shop:
    def __init__(self, bug=""):
        self.bug = bug
        self.reset()

    def reset(self):
        self.taken, self.given, self.seen, self.decline = {}, {}, set(), False

    def decline_next(self):
        self.decline = True

    def charge(self, order, amount, key):
        if self.bug == "minus allowed":
            wrong = type(amount) is not int
        elif self.bug == "part of a cent":
            wrong = not isinstance(amount, (int, float)) or amount <= 0
        else:
            wrong = type(amount) is not int or amount <= 0
        if wrong:
            raise ValueError("the amount must be a whole number above 0")
        if ("charge", key) in self.seen and self.bug != "retry charges again":
            return
        if self.bug == "remembers the order, not the key" and order in self.taken:
            return
        declined, self.decline = self.decline, False
        if declined and self.bug == "decline hidden":
            return
        if not declined or self.bug == "paid before the answer":
            self.taken[order] = self.taken.get(order, 0) + amount
        if declined:
            raise RuntimeError("declined")
        self.seen.add(("charge", key))

    def refund(self, order, amount, key):
        if ("refund", key) in self.seen and self.bug != "retry refunds again":
            return
        left = self.taken.get(order, 0) - (0 if self.bug == "forgets earlier refunds" else self.given.get(order, 0))
        if self.bug != "no refund limit" and (amount > left or (self.bug == "full refund refused" and amount == left)):
            raise ValueError("more than was paid")
        self.given[order] = self.given.get(order, 0) + amount
        self.seen.add(("refund", key))

    def total(self, order):
        return self.taken.get(order, 0) - self.given.get(order, 0)

    def args(self, *names):
        return {n: getattr(self, n) for n in names}
