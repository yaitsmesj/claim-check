"""The code being checked: what an AI might write for 'add a small cache'."""
import time


class Cache:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._items = {}

    def set(self, key, value, ttl):
        self._items[key] = (value, self._clock() + ttl)

    def get(self, key):
        item = self._items.get(key)
        if item is None or self._clock() >= item[1]:
            self._items.pop(key, None)
            return None
        return item[0]

    def delete(self, key):
        self._items.pop(key, None)
