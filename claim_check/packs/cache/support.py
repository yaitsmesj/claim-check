"""A small cache with switches for planting bugs. Used by the examples in the cache pack."""
import json


class Cache:
    def __init__(self, bug=""):
        self.bug = bug
        self.reset()

    def reset(self):
        self.items, self.now = {}, 0

    def _key(self, key):
        return {"trims keys": key.strip(), "lower case": key.lower()}.get(self.bug, key)

    def set(self, key, value, seconds):
        if self.bug == "text only":
            value = str(value)
        if self.bug == "drops empty" and not value:
            return
        key, end = self._key(key), self.now + seconds * (1000 if self.bug == "milliseconds" else 1)
        if self.bug == "keeps first lifetime" and key in self.items:
            end = self.items[key][1]
        self.items[key] = (json.dumps(value), end)

    def get(self, key):
        value, end = self.items.get(self._key(key), ("null", 0))
        if self.now >= end and self.bug != "never expires":
            return None
        return json.loads(value)

    def delete(self, key):
        if self.bug == "delete ignored":
            return
        for k in [k for k in self.items if k == key or (self.bug == "deletes by prefix" and k.startswith(key))]:
            del self.items[k]
        if self.bug == "delete empties all":
            self.items = {}

    def advance(self, seconds):
        self.now += seconds

    def args(self, *names):
        return {n: getattr(self, n) for n in names}
