"""The command line."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from claim_check import __version__, report
from claim_check.catalog import CatalogError, lint_pack, load_catalog
from claim_check.claims import ClaimError
from claim_check.gate import gate
from claim_check.runner import open_claims, run_file
from claim_check.start import new_intent, new_pack, template
from claim_check.suggest import compare, suggest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="claim-check", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    p.add_argument("--pack", type=Path, action="append", default=[], help="also use the pack in this folder")
    run = sub.add_parser("run", help="check every claim in a file (this runs your code)")
    run.add_argument("file", type=Path)
    run.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    run.add_argument("--timeout", type=float, default=60, help="seconds allowed for each claim")
    run.add_argument("--strict", action="store_true", help="also fail when something has no check")
    sub.add_parser("list", help="show the library")
    start = sub.add_parser("start", help="write a claims file for a common task, such as cache")
    start.add_argument("what", help="a pack or a single intent")
    new = sub.add_parser("new", help="make the files for your own pack or intent")
    new.add_argument("folder", type=Path, help="folder of the pack")
    new.add_argument("intent", nargs="?", help="name of an intent to add to it")
    show = sub.add_parser("show", help="show one intent in full")
    show.add_argument("intent")
    sug = sub.add_parser("suggest", help="intents that often go with a request")
    sug.add_argument("request")
    comp = sub.add_parser("compare", help="compare lists of claims made separately for one request")
    comp.add_argument("files", type=Path, nargs="+")
    g = sub.add_parser("gate", help="test the library itself: definitions and planted bugs")
    g.add_argument("intents", nargs="*")
    a = p.parse_args(argv)
    try:
        return globals()[f"_{a.command}"](a)
    except (ClaimError, CatalogError, OSError, UnicodeDecodeError) as e:
        print(f"claim-check: {e}", file=sys.stderr)
        return 2


def _run(a) -> int:
    result = run_file(a.file, a.timeout)
    if a.format == "json":
        print(json.dumps(result, indent=2))
    else:
        text = (report.as_markdown if a.format == "markdown" else report.as_text)(result)
        try:
            print(text, end="")
        except UnicodeEncodeError:
            # Escape only unprintable characters without changing the caller's stream.
            encoding = sys.stdout.encoding
            print(text.encode(encoding, "backslashreplace").decode(encoding), end="")
    return report.exit_code(result, a.strict)


def _list(a) -> int:
    for pack in load_catalog(tuple(a.pack)).packs.values():
        print(f"\n{pack.name}: {pack.description}")
        for i in pack.intents.values():
            print(f"  {i.id}  [{i.status}]{' (made of others)' if i.includes else ''}\n      {i.sentence}")
    return 0


def _start(a) -> int:
    print(template(a.what, load_catalog(tuple(a.pack))), end="")
    return 0


def _new(a) -> int:
    made = new_intent(a.folder, a.intent) if a.intent else new_pack(a.folder)
    print("Made:", *made, sep="\n  ")
    print(f"Next: fill them in, then run: claim-check --pack {a.folder} gate")
    return 0


def _show(a) -> int:
    catalog = load_catalog(tuple(a.pack))
    if a.intent not in catalog:
        raise ClaimError(f"no intent called {a.intent!r}")
    i, terms = catalog[a.intent], catalog.terms_for(a.intent)
    print(f"{i.id} v{i.version} [{i.status}]\n\n{i.sentence}\n\n{i.why}\n\nWhat the words mean:")
    for term, meaning in terms.items():
        if re.search(rf"\b{re.escape(term)}\b", i.sentence.lower()):
            print(f"  {term}: {meaning}")
    print("\nArguments:")
    for name, info in i.args.items():
        default = f" (default: {json.dumps(info['default'])})" if "default" in info else ""
        print(f"  {name} [{info['kind']}]{default}: {info['meaning']}")
    if i.includes:
        print("\nMade of: " + ", ".join(i.includes) + f"\nCheck of the whole: {i.whole}")
    print("\nA pass does not tell you:")
    for s in i.not_checked:
        print(f"  - {s}")
    return 0


def _suggest(a) -> int:
    found = suggest(a.request, load_catalog(tuple(a.pack)))
    for intent, hits in found:
        print(f"{intent.id}  (because of: {', '.join(hits)})\n    {intent.sentence}")
    print(f"\n{len(found)} suggested by word matching. This misses things, so keep your own list too.")
    return 0


def _compare(a) -> int:
    if len(a.files) < 2:
        raise ClaimError("give at least two files")
    opened = {str(f): open_claims(f, targets_needed=False) for f in a.files}
    catalog = {k: v for _, c in opened.values() for k, v in c.items()}
    result = compare({name: file for name, (file, _) in opened.items()}, catalog)
    print(f"Same in every list: {', '.join(result['agreed']) or 'none'}")
    for intent, counts in result["split"].items():
        print(f"DECIDE  {intent}: " + ", ".join(f"{name} has {n}" for name, n in counts.items()))
    print(f"Agreement: {result['agreement']:.0%}")
    return 1 if result["split"] else 0


def _gate(a) -> int:
    catalog = load_catalog(tuple(a.pack))
    wanted = [n for n in catalog if not a.intents or n in a.intents or n.split("/")[0] in a.intents]
    for name in a.intents:
        if name not in catalog and name not in catalog.packs:
            raise ClaimError(f"no pack or intent called {name!r}")
    problems = [(p.name, x) for p in catalog.packs.values() for x in lint_pack(p, catalog.packs["core"])]
    for name in wanted:
        found, n = gate(catalog[name], catalog)
        problems += [(name, x) for x in found]
        print(f"[{'FAIL' if found else ' ok '}] {name}: {n['good']} good examples, "
              f"{n['caught']}/{n['bugs']} planted bugs caught")
    for name, x in problems:
        print(f"  {name}: {x}")
    return 1 if problems else 0
