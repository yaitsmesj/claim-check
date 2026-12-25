"""Puts each mistake from bugs.toml in a copy of the shop, runs the claims, and says which ones were noticed.

Usage: python projects/shop/plant_bugs.py [--write]     (--write also updates BUGS.md)
"""
import os
import shutil
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))

from claim_check.runner import run_file  # noqa: E402


def try_bug(bug):
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "shop"
        shutil.copytree(HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
        file = copy / "shop" / bug["file"]
        code = file.read_text("utf-8")
        if code.count(bug["find"]) != 1:
            sys.exit(f"{bug['what']}: the text to replace is in {bug['file']} {code.count(bug['find'])} times, not once")
        file.write_text(code.replace(bug["find"], bug["put"]), "utf-8")
        claims = run_file(copy / "claims.toml")["claims"]
    broken = [c for c in claims if c["verdict"] == "could not run"]
    return bug, [c for c in claims if c["verdict"] == "failed"], broken


def main():
    if any(c["verdict"] != "passed" for c in run_file(HERE / "claims.toml")["claims"]):
        sys.exit("the claims don't pass on the shop without a mistake in it")
    bugs = tomllib.loads((HERE / "bugs.toml").read_text("utf-8"))["bug"]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = list(pool.map(try_bug, bugs))
    noticed = [r for r in results if r[1]]
    lines = ["# Mistakes planted in the shop", "",
             "Made by `python projects/shop/plant_bugs.py --write`. Don't edit it by hand.", "",
             f"**{len(noticed)} of {len(results)} noticed.** We chose these mistakes ourselves, so this is not a measure of "
             "how many real bugs the checks find.", "", "| Mistake | Noticed by | What the report says |", "|---|---|---|"]
    surprises = 0
    for bug, failed, broken in results:
        surprise = bool(failed) == bug.get("missed", False)
        surprises += surprise
        print(f"[{'noticed' if failed else 'MISSED '}]{' (unexpected!)' if surprise else ''} {bug['what']}")
        if broken:
            print(f"    could not run: {broken[0]['intent']}: {broken[0]['detail']}")
        says = failed[0]["detail"].replace("|", "\\|").replace("\n", " ") if failed else "Nothing. Can you write a check?"
        lines.append(f"| {bug['what']} | {'<br>'.join('`' + c['intent'] + '`' for c in failed) or '**nobody**'} | {says} |")
    print(f"\n{len(noticed)} of {len(results)} noticed")
    if "--write" in sys.argv:
        (HERE / "BUGS.md").write_text("\n".join(lines) + "\n", "utf-8")
    return 1 if surprises else 0


if __name__ == "__main__":
    sys.exit(main())
