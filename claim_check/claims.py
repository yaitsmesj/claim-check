"""Reads a claims file: which intents apply to which code, what has no check, and what is left to people."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field

from claim_check.catalog import Intent

TOP = {"packs", "request", "claim", "no_check", "left_to_you"}


class ClaimError(Exception):
    """The claims file can't be used as written."""


@dataclass
class Claim:
    intent: str
    about: str
    args: dict


@dataclass
class ClaimFile:
    request: str = ""
    claims: list[Claim] = field(default_factory=list)
    no_check: list[str] = field(default_factory=list)
    left_to_you: list[str] = field(default_factory=list)


def _says(data: dict, key: str) -> list[str]:
    items = data.get(key, [])
    if not isinstance(items, list) or not all(isinstance(i, str) and i.strip() for i in items):
        raise ClaimError(f"{key} must be a list of texts")
    return items


def _read(text: str) -> dict:
    try:
        return tomllib.loads(text)
    except (tomllib.TOMLDecodeError, RecursionError) as e:
        raise ClaimError(f"not a TOML file: {e}") from e


def packs_named(text: str) -> list[str]:
    """Folders of extra packs, relative to the claims file."""
    return _says(_read(text), "packs")


def parse(text: str, catalog: dict[str, Intent], targets_needed: bool = True) -> ClaimFile:
    """With targets_needed=False only the choice of intents is read, which is enough to compare two lists."""
    data = _read(text)
    if set(data) - TOP:
        raise ClaimError(f"unknown keys: {sorted(set(data) - TOP)}; use {sorted(TOP)}")
    request = data.get("request", "")
    if not isinstance(request, str):
        raise ClaimError("request must be text")
    entries = data.get("claim", [])
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ClaimError("write each claim as [[claim]]")
    claims = []
    for number, entry in enumerate(entries, 1):
        entry = dict(entry)
        name, about = entry.pop("intent", None), entry.pop("about", None)
        if not isinstance(name, str) or name not in catalog:
            raise ClaimError(f"claim {number}: no intent called {name!r} (see: claim-check list)")
        if not isinstance(about, str) or not about.strip():
            raise ClaimError(f"claim {number} ({name}): say what it is about, in your own words")
        if targets_needed:
            intent = catalog[name]
            missing, extra = intent.required - set(entry), set(entry) - set(intent.args)
            if missing:
                raise ClaimError(f"claim {number} ({name}): missing {sorted(missing)} (see: claim-check show {name})")
            if extra:
                raise ClaimError(f"claim {number} ({name}): unknown {sorted(extra)}; use {sorted(intent.args)}")
        claims.append(Claim(name, about, entry))
    found = ClaimFile(request, claims, _says(data, "no_check"), _says(data, "left_to_you"))
    if not (found.claims or found.no_check or found.left_to_you):
        raise ClaimError("the file is empty: no claims, no gaps and nothing left to you")
    return found
