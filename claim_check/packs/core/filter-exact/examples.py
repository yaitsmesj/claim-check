ITEMS = [{"name": "Red shoe", "sold": False}, {"name": "red hat", "sold": True}, {"name": "Blue hat", "sold": False}]


def keep(item, query):
    return query.lower() in item["name"].lower()


def search(items, query):
    return [i for i in items if query.lower() in i["name"].lower()]


BASE = {"items": ITEMS, "queries": ["red", "hat", "HAT", "zzz"], "keep": keep}


def good():
    yield "search", {"target": search, **BASE}
    yield "other order", {"target": lambda items, q: search(items, q)[::-1], **BASE}


def bugs():
    yield "case matters", {"target": lambda items, q: [i for i in items if q in i["name"]], **BASE}
    yield "returns everything", {"target": lambda items, q: items, **BASE}
    yield "returns nothing", {"target": lambda items, q: [], **BASE}
    yield "first page only", {"target": lambda items, q: search(items, q)[:1], **BASE}
    yield "repeats an item", {"target": lambda items, q: search(items, q) + search(items, q)[:1], **BASE}
    yield "changes the items", {"target": lambda items, q: [i for i in search(items, q) if i.update(sold=False) is None], **BASE}
