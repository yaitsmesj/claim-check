"""Finds intents that often go with a request, and compares lists made by different people or AIs."""
from __future__ import annotations

import re
from collections import Counter

from claim_check.catalog import Intent
from claim_check.claims import ClaimFile


def suggest(request: str, catalog: dict[str, Intent]) -> list[tuple[Intent, list[str]]]:
    """Intents whose trigger words appear in the request. Plain word matching, no AI, so it misses things."""
    text = re.sub(r"[\s-]+", " ", request.lower())  # sign-in and sign in are the same words
    found = []
    for intent in catalog.values():
        hits = [w for w in intent.suggest_when if re.search(rf"\b{re.escape(w)}\b", text)]
        if hits:
            found.append((intent, hits))
    return sorted(found, key=lambda f: (-len(f[1]), f[0].id))


def compare(files: dict[str, ClaimFile], catalog: dict[str, Intent]) -> dict:
    """Which intents every list has, and which only some have. Disagreement is a question for a person.

    An intent made of others counts as its parts, so choosing the parts one by one is the same choice.
    """
    def parts(intent_id: str) -> list[str]:
        intent = catalog[intent_id]
        return [*intent.includes, intent.whole] if intent.includes else [intent_id]

    counts = {name: Counter(p for c in f.claims for p in parts(c.intent)) for name, f in files.items()}
    intents = sorted({i for c in counts.values() for i in c})
    agreed = [i for i in intents if len({c[i] for c in counts.values()}) == 1]
    split = {i: {name: c[i] for name, c in counts.items()} for i in intents if i not in agreed}
    return {"agreed": agreed, "split": split,
            "agreement": round(len(agreed) / len(intents), 3) if intents else 1.0}
