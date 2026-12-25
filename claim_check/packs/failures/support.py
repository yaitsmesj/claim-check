"""An order service that needs a mail server, with switches for planting bugs."""


class Orders:
    def __init__(self, bug=""):
        self.bug = bug
        self.reset()

    def reset(self):
        self.orders, self.down, self.calls = [], False, 0

    def break_it(self):
        self.down = True

    def mend(self):
        self.down = False

    def _send(self):
        self.calls += 1
        if self.down:
            raise ConnectionError("mail server is down")

    def action(self):
        if self.bug == "saves first":
            self.orders.append("order")
        tries = {"tries far too often": 50, "never calls": 0}.get(self.bug, 3)
        for left in range(tries, 0, -1):
            try:
                self._send()
                break
            except ConnectionError:
                if left > 1:
                    continue
                if self.bug == "stays closed":
                    self._send = self._closed
                if self.bug == "hides the error":
                    return None
                if self.bug == "unplanned error":
                    raise KeyError("mail") from None
                raise
        if self.bug != "saves first":
            self.orders.append("order")

    def _closed(self):
        self.calls += 1
        raise ConnectionError("given up for good")

    def state(self):
        return self.orders

    def attempts(self):
        return self.calls

    def args(self, *names):
        return {n: getattr(self, n) for n in names}
