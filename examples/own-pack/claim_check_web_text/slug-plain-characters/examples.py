import re

TITLES = {"inputs": {"generate": "text", "count": 100, "seed": 1}}


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "untitled"


def good():
    yield "slug", {"target": slug, **TITLES}
    yield "always a number", {"target": lambda title: "page-1", **TITLES}


def bugs():
    yield "only replaces spaces", {"target": lambda t: t.lower().replace(" ", "-"), **TITLES}
    yield "empty for other alphabets", {"target": lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-"), **TITLES}
    yield "keeps accents", {"target": lambda t: re.sub(r"\W+", "-", t.lower()).strip("-") or "untitled", **TITLES}
