"""Sets of inputs. The same description always gives the same inputs, in the same order."""
from __future__ import annotations

import random


class BadInputs(Exception):
    """The description of the inputs is wrong."""


AWKWARD_TEXT = ["", " ", "\n", "\t", "a", " a ", "0", "-1", "null", "true", "é", "日本語", "🙂", "e\u0301",
                "'", '"', "\\", "a,b", "a\nb", "a\r\nb", "<b>x</b>", "%s %d", "{}", "[]", "#", ";", "=",
                "\u200b", "\x00", "../x", "A" * 1000]
AWKWARD_INTEGERS = [0, 1, -1, 2, 10, 127, 128, 255, 256, 2**31 - 1, 2**31, -2**31, 2**53, 2**63, -2**63]


def _text(r: random.Random, size: int) -> str:
    alphabets = ["abc xyz", "0123456789.-", "\"'\\{}[]<>,:;=#\n\t ", "éßñ日本🙂"]
    return "".join(r.choice(r.choice(alphabets)) for _ in range(r.randrange(size + 1)))


def _fraction(r: random.Random) -> float:
    """Never a whole number: JavaScript can't tell 1.0 from 1, so that would be a false alarm."""
    return r.randrange(-1000, 1000) + r.randrange(1, 8) / 8


def _json(r: random.Random, depth: int):
    kind = r.choice(["text", "int", "bool", "null", "float"] + (["list", "dict"] * 2 if depth else []))
    if kind == "list":
        return [_json(r, depth - 1) for _ in range(r.randrange(4))]
    if kind == "dict":
        return {_text(r, 6): _json(r, depth - 1) for _ in range(r.randrange(4))}
    return {"text": lambda: _text(r, 12), "int": lambda: r.randrange(-10**6, 10**6),
            "bool": lambda: r.random() < 0.5, "null": lambda: None,
            "float": lambda: _fraction(r)}[kind]()


def _flat(r: random.Random) -> dict:
    return {f"key{i}": _text(r, 12) for i in range(r.randrange(5))}


GENERATORS = {
    "text": (AWKWARD_TEXT, lambda r: _text(r, 30)),
    "integers": (AWKWARD_INTEGERS, lambda r: r.randrange(-10**12, 10**12)),
    "json": ([None, True, 0, 1.5, 1.07, 0.05, 10.01, "", [], {}, {"": ""}, [[]], {"a": [1, 0.5, True]}], lambda r: _json(r, 3)),
    "json-objects": ([{}, {"": ""}, {"a": None}, {"a": {"b": []}}],
                     lambda r: {_text(r, 6): _json(r, 2) for _ in range(r.randrange(5))}),
    "text-records": ([{}, {"a": ""}, {"a": "x\ny"}, {"a": '"'}, {"a": "\\"}], _flat),
}


def make_inputs(spec) -> list:
    """A list stays as it is. A table such as {generate = "text", count = 200, seed = 1} is filled in."""
    if isinstance(spec, list):
        return spec
    if not isinstance(spec, dict):
        raise BadInputs("inputs must be a list or a table")
    extra = set(spec) - {"generate", "count", "seed", "also"}
    if extra:
        raise BadInputs(f"unknown keys in inputs: {sorted(extra)}")
    if spec.get("generate") not in GENERATORS:
        raise BadInputs(f"generate must be one of {sorted(GENERATORS)}")
    count, seed, also = spec.get("count", 200), spec.get("seed", 1), spec.get("also", [])
    if type(count) is not int or not 1 <= count <= 100_000:
        raise BadInputs("count must be a whole number from 1 to 100000")
    if type(seed) is not int or not isinstance(also, list):
        raise BadInputs("seed must be a whole number and also must be a list")
    awkward, make = GENERATORS[spec["generate"]]
    r = random.Random(seed)
    found = list(also) + list(awkward)[:count]
    return found + [make(r) for _ in range(count - min(count, len(awkward)))]
