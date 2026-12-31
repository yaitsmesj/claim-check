"""Writes starting files: a claims file for a task, or the files for a new pack or intent."""
from __future__ import annotations

import json
import re
from pathlib import Path

from claim_check.catalog import Catalog, Intent, Pack, load_pack
from claim_check.claims import ClaimError


def _toml(value) -> str:
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{k} = {_toml(v)}" for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(_toml(v) for v in value) + "]"
    # JSON and TOML write texts the same way, except for surrogate pairs and the DEL character. Other characters outside
    # ASCII are written as numbers, because Windows can save redirected output in an encoding that TOML doesn't allow.
    return re.sub(r"[^\x00-\x7e\ud800-\udfff]", lambda m: f"\\u{ord(m[0]):04x}" if ord(m[0]) < 0x10000
                  else f"\\U{ord(m[0]):08x}", json.dumps(value, ensure_ascii=False))


ADAPTER_FILE = {"python": "my_adapter.py", "node": "my_adapter.mjs"}


NODE_CANNOT = {
    "core/input-unchanged": "it works for Python functions only",
    "core/secret-not-in-output": "what a session logs is not seen; use a command, see docs/adapters.md",
    "core/login-required": 'it needs a website; write site = "http://localhost:3000" with the address of a test copy',
    "signin/session-cookie-flags": 'it needs a website; write site = "http://localhost:3000" with the address of a test copy',
}


def _target(name: str, language: str) -> str:
    if name == "site" or name.endswith("_site"):
        return f'{{ start = "python:my_adapter:{name}" }}'
    if language == "node":
        return f'{{ session = ["node", "{ADAPTER_FILE[language]}"], call = "{name}" }}'
    return f'"python:my_adapter:{name}"'


def _functions(intents: list[Intent]) -> dict[tuple[str, str], str]:
    """Which function of the adapter each target of each intent calls.

    The intents of a pack are made to share them. Intents of different packs, or of core, share one only for the same job.
    """
    users = {}
    for intent in intents:
        pack, own = intent.id.split("/")
        for name, info in intent.args.items():
            if info["kind"] == "target":
                users.setdefault(name, {}).setdefault(own if pack == "core" else pack, []).append((intent.id, info["meaning"]))
    functions = {}
    for name, groups in users.items():
        same = name != "target" and len({meaning for found in groups.values() for _, meaning in found}) == 1
        for group, found in groups.items():
            for intent_id, _ in found:
                functions[intent_id, name] = name if same or len(groups) == 1 else f"{group.replace('-', '_')}_{name}"
    return functions


def _claim(intent: Intent, language: str, functions: dict[tuple[str, str], str]) -> list[str]:
    lines = ["[[claim]]", f"intent = {_toml(intent.id)}", 'about = "TODO: say in your own words what this is about"']
    for name, info in intent.args.items():
        note = info["meaning"].replace("\n", " ")
        if "default" in info:
            if name == "given_as" and language == "node":  # a running program can't be given environment variables
                lines.append(f'{name} = "argument"  # {note}')
            else:
                lines.append(f"# {name} = {_toml(info['default'])}  # optional, and this is what it is without it. {note}")
        elif info["kind"] == "target":
            lines.append(f"{name} = {_target(functions[intent.id, name], language)}  # {note}")
        else:
            empty = {"list": "[]", "table": "{}", "text": '""', "choice": _toml(info.get("choices", [""])[0]),
                     "inputs": '{ generate = "text", count = 200, seed = 1 }', "any": '"TODO"'}[info["kind"]]
            lines.append(f"{name} = {empty}  # {note}")
    return lines + [""]


def _chosen(names: list[str], catalog: Catalog) -> tuple[list[Intent], list[Pack]]:
    """The intents behind these names, each one once, and the packs that were named as a whole."""
    intents, packs = {}, []
    for name in names:
        found, pack = _one(name, catalog)
        intents.update({i.id: i for i in found})
        packs += [pack] if pack and pack not in packs else []
    return list(intents.values()), packs


def _one(what: str, catalog: Catalog) -> tuple[list[Intent], Pack | None]:
    """One intent, or those of a pack that are not already part of a bigger one."""
    if what in catalog:
        return [catalog[what]], None
    if what in catalog.packs and what != "core":
        pack = catalog.packs[what]
        inside = {i for x in pack.intents.values() for i in [*x.includes, x.whole]}
        return [x for x in pack.intents.values() if x.id not in inside], pack
    raise ClaimError(f"nothing called {what!r}; use a pack ({', '.join(sorted(set(catalog.packs) - {'core'}))}) "
                     "or an intent from: claim-check list")


def template(what: list[str], catalog: Catalog, language: str = "python", packs: list[str] = []) -> str:
    """A claims file to fill in. `packs` are the folders of extra packs that it needs."""
    intents, whole = _chosen(what, catalog)
    functions = _functions(intents)
    for intent in intents:
        if language == "node" and intent.id in NODE_CANNOT:
            raise ClaimError(f"{intent.id} can't use a node adapter: {NODE_CANNOT[intent.id]}")
    lines = ['request = "TODO: paste what you asked for"', ""]
    if packs:
        lines += [f"packs = {_toml(packs)}", ""]
    for key, about in (("no_check", "Asked for, but no claim below covers it."), ("left_to_you", "A person decides.")):
        items = [i for pack in whole for i in getattr(pack, key)]
        lines += [f"# {about}", f"{key} = [", *(f"    {_toml(i)}," for i in items), "]", ""]
    for intent in intents:
        lines += _claim(intent, language, functions)
    return "\n".join(lines)


_PYTHON_ADAPTER = '''"""Connects claims.toml to the code being checked.

Call the real code here. Don't copy its logic and don't catch its errors: an error is how a check sees a refusal.
Replace only the outside world, such as the clock, the payment provider or the mail service.
"""
import os
import sys

# If the code is in a folder such as src: sys.path.insert(0, "src")
# from your_project import the_real_code


def todo(name):
    """Stops the run, so an unfinished adapter can never pass. Remove it when no function uses it."""
    print(f"my_adapter.py: {name} is not filled in yet", file=sys.__stderr__, flush=True)
    os._exit(3)
'''

_NODE_ADAPTER = """// Connects claims.toml to the code being checked: one line of JSON in, one line of JSON out.
//
// Call the real code in the actions. Don't copy its logic, and let its errors through: the loop at the end reports them,
// and an error is how a check sees a refusal.
// Replace only the outside world, such as the clock, the payment provider or the mail service.
// Print nothing else on standard output; use console.error for messages.
import { writeSync } from "node:fs";
import { createInterface } from "node:readline";

// import { theRealCode } from "./src/your-code.js";

// Stops the run, so an unfinished adapter can never pass. Remove it when no action uses it.
function todo(name) {
  writeSync(1, `my_adapter.mjs: ${name} is not filled in yet\\n`);
  process.exit(3);
}

const actions = {
ACTIONS
};

for await (const line of createInterface({ input: process.stdin })) {
  const { call, args } = JSON.parse(line);
  const action = actions[call] ?? (() => todo(call));
  let answer;
  try {
    answer = { value: (await action(...args)) ?? null };
  } catch (e) {
    answer = { error: e?.name ?? "Error", message: String(e?.message ?? e) };
  }
  console.log(JSON.stringify(answer));
}
"""


def adapter(what: list[str], catalog: Catalog, language: str) -> str:
    """The adapter that goes with template(): one unfinished function for each thing the claims call."""
    intents = _chosen(what, catalog)[0]
    meanings = {(i.id, name): info["meaning"].replace("\n", " ") for i in intents for name, info in i.args.items()}
    calls = {}
    for key, function in _functions(intents).items():
        if meanings[key] not in calls.setdefault(function, meanings[key]):
            calls[function] += f" In {key[0]}: {meanings[key]}"
    if language == "node":
        return _NODE_ADAPTER.replace("ACTIONS", "\n".join(
            f"  // {note}\n  {name}: (...args) => todo({_toml(name)})," for name, note in calls.items()))
    return _PYTHON_ADAPTER + "".join(
        f"\n\n# {note}\ndef {name}(*args):\n    todo({_toml(name)})\n" for name, note in calls.items())


def start_files(what: list[str], catalog: Catalog, language: str, folder: Path, packs: list[str] = []) -> list[Path]:
    """Write the claims file and its adapter next to each other. Never replaces a file."""
    return _write({folder / "claims.toml": template(what, catalog, language, packs),
                   folder / ADAPTER_FILE[language]: adapter(what, catalog, language)})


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
