"""Runs claims. Each one runs in its own process with a time limit."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from claim_check.catalog import Catalog, Intent, load_catalog, load_check
from claim_check.claims import Claim, ClaimFile, packs_named, parse
from claim_check.core import COULD_NOT_RUN, FAILED, PASSED, CouldNotRun, Result, combine, judge
from claim_check.inputs import BadInputs, make_inputs
from claim_check.targets import BadTarget, Sabotaged, make_target


PRINTED = "printed.txt"


def prepare(intent: Intent, args: dict) -> dict:
    ready = {}
    for name, info in intent.args.items():
        if name not in args and "default" not in info:
            raise CouldNotRun(f"{name} is missing")
        value = args.get(name, info.get("default"))
        kind = info["kind"]
        if kind == "target":
            value = make_target(value)
        elif kind == "inputs":
            value = make_inputs(value)
        elif kind == "list" and not isinstance(value, list):
            raise CouldNotRun(f"{name} must be a list")
        elif kind == "text" and not isinstance(value, str):
            raise CouldNotRun(f"{name} must be text")
        elif kind == "table" and not isinstance(value, dict):
            raise CouldNotRun(f"{name} must be a table")
        elif kind == "choice" and value not in info["choices"]:
            raise CouldNotRun(f"{name} must be one of {info['choices']}")
        ready[name] = value
    return ready


def run_one(intent: Intent, args: dict, sabotage: bool = True) -> Result:
    """Run a single check, then run it again against deliberately wrong code.

    A check that still passes on wrong code isn't connected to anything, so it doesn't count.
    """
    try:
        ready = prepare(intent, args)
    except (CouldNotRun, BadTarget, BadInputs) as e:
        return Result(COULD_NOT_RUN, str(e))
    check = load_check(intent)
    result = judge(check, ready)
    result.touched = [t.touched for n, t in ready.items() if intent.args[n]["kind"] == "target" and t.touched]
    if sabotage and result.verdict == PASSED:
        if not intent.sabotage:
            return Result(COULD_NOT_RUN, "this intent has no [sabotage], so a pass could mean nothing. Run: claim-check gate",
                          result.cases, result.touched)
        for name, how in intent.sabotage.items():
            broken = judge(check, {**ready, name: Sabotaged(how=how, real=ready[name])})
            if broken.verdict == PASSED:
                return Result(COULD_NOT_RUN, f"not connected: the check still passes when {name} gives wrong answers",
                              result.cases, result.touched)
    return result


def run_intent(intent: Intent, args: dict, catalog: dict[str, Intent]) -> tuple[Result, list[tuple[str, Result]]]:
    """Run an intent. One made of others gives a result for each part as well as the whole."""
    if not intent.includes:
        return run_one(intent, args), []
    parts = []
    for child in [*intent.includes, intent.whole]:
        wanted = {k: v for k, v in args.items() if k in catalog[child].args}
        parts.append((child, run_one(catalog[child], wanted)))
    results = [r for _, r in parts]
    first = next((f"{n}: {r.detail}" for v in (FAILED, COULD_NOT_RUN) for n, r in parts if r.verdict == v), "")
    touched = sorted({t for r in results for t in r.touched})
    return Result(combine(results), first, sum(r.cases for r in results), touched), parts


def open_claims(path: Path, targets_needed: bool = True) -> tuple[ClaimFile, Catalog]:
    """Read a claims file together with the packs it names."""
    text = Path(path).read_text("utf-8")
    catalog = load_catalog(tuple(Path(path).resolve().parent / p for p in packs_named(text)))
    return parse(text, catalog, targets_needed), catalog


def run_file(path: Path, timeout: float = 60) -> dict:
    """Run every claim in a file and return the report as plain data."""
    path = Path(path).resolve()
    file, catalog = open_claims(path)
    rows = []
    for number, claim in enumerate(file.claims):
        data = _in_own_process(path, number, timeout)
        pack = catalog.pack_of(claim.intent)
        rows.append({"intent": claim.intent, "pack": f"{pack.name} {pack.fingerprint}", "version": catalog[claim.intent].version,
                     "status": catalog[claim.intent].status, "about": claim.about,
                     "sentence": describe(catalog[claim.intent], claim), **data})
    return {"request": file.request, "claims": rows, "no_check": file.no_check, "left_to_you": file.left_to_you}


def describe(intent: Intent, claim: Claim) -> str:
    text = intent.sentence
    for name, info in intent.args.items():
        text = text.replace("{" + name + "}", _say(claim.args.get(name, info.get("default"))))
    return text


def _say(value) -> str:
    if isinstance(value, dict) and "command" in value:
        return "`" + " ".join(map(str, value["command"])) + "`"
    if isinstance(value, dict) and set(value) == {"start"}:
        value = value["start"]
    if isinstance(value, dict) and "session" in value:
        return f"`{value.get('call')}`"
    if isinstance(value, dict) and "generate" in value:
        extra = f" plus {len(value['also'])} listed" if value.get("also") else ""
        return f"{value.get('count', 200)} generated {value['generate']} inputs{extra}"
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    if isinstance(value, str) and value.startswith("python:"):
        text = value[len("python:"):]
    return "`" + (text if len(text) < 90 else text[:87] + "...") + "`"


def _in_own_process(path: Path, number: int, timeout: float) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "result.json"
        env = {"PYTHONDONTWRITEBYTECODE": "1", **os.environ}  # leave no extra files in the project
        env["PYTHONPATH"] = os.pathsep.join(
            [str(Path(__file__).parent.parent), str(path.parent), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
        command = [sys.executable, "-m", "claim_check.worker", str(path), str(number), str(out)]
        try:
            done = subprocess.run(command, cwd=path.parent, env=env, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {**Result(COULD_NOT_RUN, f"no answer after {timeout:g} seconds").to_dict(), "parts": []}
        if not out.exists():
            printed = out.with_name(PRINTED)  # by a call that never came back
            said = printed.read_bytes().strip() if printed.exists() else b""
            last = (said or done.stderr).decode("utf-8", "replace").strip().splitlines()[-1:] or ["no message"]
            return {**Result(COULD_NOT_RUN, f"the process ended early: {last[0]}").to_dict(), "parts": []}
        return json.loads(out.read_text("utf-8"))
