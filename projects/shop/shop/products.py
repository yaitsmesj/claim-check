"""The list of products: pages, search, sorting, and a cache for prices."""
import json
import time


class Prices:
    """Prices are read often and change rarely, so they are cached for a while."""

    def __init__(self, clock=time.monotonic, seconds=60):
        self.stored, self.cache, self.clock, self.seconds = {}, {}, clock, seconds

    def put(self, key, value, seconds):
        self.cache[key] = (value, self.clock() + seconds)

    def cached(self, key):
        value, end = self.cache.get(key, (None, 0))
        if self.clock() >= end:
            self.cache.pop(key, None)
            return None
        return value

    def drop(self, key):
        self.cache.pop(key, None)

    def change(self, product, price):
        self.stored[product] = price
        self.drop(product)

    def read(self, product):
        price = self.cached(product)
        if price is None:
            price = self.stored[product]
            self.put(product, price, self.seconds)
        return price


def page(products, token=None, size=4):
    start = token or 0
    end = start + size
    return {"items": products[start:end], "next": end if end < len(products) else None}


def search(products, words):
    """Products whose name holds every word, in any case."""
    wanted = words.casefold().split()
    return [p for p in products if all(w in p["name"].casefold() for w in wanted)]


def cheapest_first(products):
    return sorted(products, key=lambda p: p["price"])


def export_products(products):
    return json.dumps(products, ensure_ascii=False)


def import_products(text):
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as e:
        raise ValueError("this is not an export of products") from e
