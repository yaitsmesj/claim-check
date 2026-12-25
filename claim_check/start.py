"""Writes starting files: a claims file for a task, or the files for a new pack or intent."""
from __future__ import annotations

import json
import re
from pathlib import Path

from claim_check.catalog import Catalog, Intent, load_pack
from claim_check.claims import ClaimError


def _toml(value) -> str:
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {_toml(v)}" for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(_toml(v) for v in value) + "]"
    # JSON and TOML write texts the same way, except for surrogate pairs and the DEL character.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def _claim(intent: Intent) -> list[str]:
    lines = ["[[claim]]", f"intent = {_toml(intent.id)}", 'about = "TODO: say in your own words what this is about"']
    for name, info in intent.args.items():
        note = info["meaning"].replace("\n", " ")
        if "default" in info:
            lines.append(f"# {name} = {_toml(info['default'])}  # optional. {note}")
        elif info["kind"] == "target":
            lines.append(f'{name} = "python:my_adapter:{name}"  # {note}')
        else:
            empty = {"list": "[]", "table": "{}", "text": '""', "choice": _toml(info.get("choices", [""])[0]),
                     "inputs": '{ generate = "text", count = 200, seed = 1 }', "any": '"TODO"'}[info["kind"]]
            lines.append(f"{name} = {empty}  # {note}")
    return lines + [""]


def template(what: str, catalog: Catalog) -> str:
    """A claims file to fill in. For a pack it holds the intents that are not already part of a bigger one."""
    if what in catalog:
        intents, pack = [catalog[what]], None
    elif what in catalog.packs and what != "core":
        pack = catalog.packs[what]
        inside = {i for x in pack.intents.values() for i in [*x.includes, x.whole]}
        intents = [x for x in pack.intents.values() if x.id not in inside]
    else:
        raise ClaimError(f"nothing called {what!r}; use a pack ({', '.join(sorted(set(catalog.packs) - {'core'}))}) "
                         "or an intent from: claim-check list")
    lines = ['request = "TODO: paste what you asked for"', ""]
    if pack:
        for key, items in (("no_check", pack.no_check), ("left_to_you", pack.left_to_you)):
            lines += [f"{key} = [", *(f"    {_toml(i)}," for i in items), "]", ""]
    for intent in intents:
        lines += _claim(intent)
    return "\n".join(lines)


def _write(files: dict[Path, str]) -> list[Path]:
    for path in files:
        if path.exists():
            raise ClaimError(f"{path} already exists")
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    return list(files)


def _name(text: str) -> str:
    if not re.fullmatch(r"[a-z]+(-[a-z]+)*", text):
        raise ClaimError(f"{text!r}: use lower-case words joined by hyphens")
    return text


def new_pack(folder: Path) -> list[Path]:
    name = _name(Path(folder).resolve().name)
    return _write({Path(folder) / "pack.toml": f'''name = "{name}"
version = 1
description = "TODO"
tasks = []        # words people use when they ask for this, such as "login"
maintainers = []
no_check = []     # what this pack can't check yet
left_to_you = []  # what a person has to decide
''', Path(folder) / "terms.toml": '# word = "What it means in this pack."\n'})


def new_intent(folder: Path, name: str) -> list[Path]:
    pack, folder = load_pack(folder), Path(folder) / _name(name)
    return _write({
        folder / "intent.toml": f'''id = "{pack.name}/{name}"
version = 1
sentence = "For each input in {{inputs}}, {{target}} returns TODO."
why = "TODO: what goes wrong without it?"
status = "tested"
reviewers = []
not_checked = []   # what does a pass not tell you?
suggest_when = []  # words in a request that should bring this up

# Swap in a target that gives wrong answers: the check has to notice.
[sabotage]
target = "junk"

[args.target]
kind = "target"
meaning = "The code to call."

[args.inputs]
kind = "inputs"
meaning = "The inputs to try."
''',
        folder / "check.py": '''from claim_check.targets import short


def check(ctx, target, inputs):
    for value in inputs:
        ctx.case()
        result = target.call(value)
        if not result.ok:
            ctx.fail(f"input {short(value)} ended with {result.describe()}")
        ctx.cannot_run("TODO: compare result.value with what it must be")
''',
        folder / "examples.py": '''def good():
    """At least 2 pieces of code for which the claim is true."""
    yield "TODO", {"target": lambda x: x, "inputs": ["a"]}


def bugs():
    """At least 3 pieces of code with a bug that people really make."""
    yield "TODO", {"target": lambda x: None, "inputs": ["a"]}
'''})
