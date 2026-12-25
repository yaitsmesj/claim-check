"""Charges and refunds. Amounts are whole cents. The provider does the real work."""


class PaymentRefused(Exception):
    pass


class Payments:
    def __init__(self, provider):
        self.provider, self.paid, self.refunded, self.done = provider, {}, {}, {}

    @staticmethod
    def _check(amount):
        if type(amount) is not int or amount <= 0:
            raise PaymentRefused("the amount must be a whole number of cents above 0")

    def charge(self, order, amount, key):
        self._check(amount)
        if ("charge", key) not in self.done:
            self.done["charge", key] = self.provider.charge(order, amount)
            self.paid[order] = self.paid.get(order, 0) + amount
        return self.done["charge", key]

    def refund(self, order, amount, key):
        self._check(amount)
        if ("refund", key) not in self.done:
            left = self.paid.get(order, 0) - self.refunded.get(order, 0)
            if amount > left:
                raise PaymentRefused(f"only {left} is left to refund")
            self.done["refund", key] = self.provider.refund(order, amount)
            self.refunded[order] = self.refunded.get(order, 0) + amount
        return self.done["refund", key]
