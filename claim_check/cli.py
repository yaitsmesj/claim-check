"""The command line."""
from __future__ import annotations

import argparse
import contextlib
import json
import re
import signal
import sys
from pathlib import Path

from claim_check import __version__, breadth, issues, report, reviews
from claim_check.catalog import CatalogError, lint_pack, load_catalog
from claim_check.claims import ClaimError
from claim_check.gate import gate
from claim_check.runner import open_claims, run_file
from claim_check.start import ADAPTER_FILE, new_intent, new_pack, start_files, template
from claim_check.suggest import compare, suggest


EXIT_CODES = """exit codes:
  0  every claim passed
  1  a claim failed
  2  something has no answer: a claim could not run, or the claims file or an option is wrong
"""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="claim-check", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    p.add_argument("--pack", type=Path, action="append", default=[], help="also use the pack in this folder")
    run = sub.add_parser("run", help="check every claim in a file (this runs your code)", epilog=EXIT_CODES,
                         formatter_class=argparse.RawDescriptionHelpFormatter)
    run.add_argument("file", type=Path)
    run.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    run.add_argument("--timeout", type=float, default=60, help="seconds allowed for each claim")
    run.add_argument("--strict", action="store_true", help="exit with 2 when something is listed in no_check")
    sub.add_parser("list", help="show the library")
    start = sub.add_parser("start", help="write a claims file for a common task, such as cache")
    start.add_argument("what", nargs="+", help="packs or single intents")
    start.add_argument("--adapter", choices=sorted(ADAPTER_FILE),
                       help="write claims.toml and an adapter to fill in to this folder, instead of printing the claims")
    new = sub.add_parser("new", help="make the files for your own pack or intent")
    new.add_argument("folder", type=Path, help="folder of the pack")
    new.add_argument("intent", nargs="?", help="name of an intent to add to it")
    show = sub.add_parser("show", help="show one intent in full")
    show.add_argument("intent")
    sug = sub.add_parser("suggest", help="intents that often go with a request")
    sug.add_argument("request", help="the request in words, or a file that holds it")
    comp = sub.add_parser("compare", help="compare lists of claims made separately for one request")
    comp.add_argument("files", type=Path, nargs="+")
    g = sub.add_parser("gate", help="test the library itself: definitions and planted bugs")
    g.add_argument("intents", nargs="*")
    rv = sub.add_parser("reviews", help="which model families reviewed a change, and where reviews are missing")
    rv.add_argument("--base", default="origin/main", help="where the change starts (default: origin/main)")
    rv.add_argument("--head", default="HEAD", help="where the change ends (default: HEAD)")
    rv.add_argument("--notes", type=Path, action="append", default=[], help="also read notes from this text file")
    rv.add_argument("--comments", type=Path, help="GitHub comments as JSON, from gh api .../issues/N/comments")
    rv.add_argument("--bots", default="github-actions[bot]",
                    help="bots whose comments count, with commas between them (default: github-actions[bot])")
    rv.add_argument("--github-reviews", type=Path, help="reviews made with GitHub's button, from gh api .../pulls/N/reviews")
    rv.add_argument("--issue", type=Path, action="append", default=[],
                    help="an issue that this change solves, from gh api .../issues/N: its \"Review by\" counts too")
    rv.add_argument("--author", action="append", default=[],
                    help="who wrote the change: a maker such as anthropic, or a GitHub name. Those that the commits name are found")
    rv.add_argument("--rules", type=Path, help="risk rules in a TOML file (see docs/review-notes.md)")
    rv.add_argument("--format", choices=["text", "markdown", "json", "badge"], default="text")
    rv.add_argument("--strict", action="store_true", help="exit with 1 when there is a gap")
    rv.add_argument("--each", action="store_true",
                    help="one row for each commit, following the first parent: on main, one per pull request")
    rv.add_argument("--last", type=int, default=0, help="with --each, only the newest N commits")
    rv.add_argument("--no-trailers", action="store_true",
                    help="don't count notes in commit messages, such as in a pull request from a fork")
    nt = sub.add_parser("note", help="write one review note, for a commit message or a comment")
    nt.add_argument("--family", default="", help="who made the model, such as anthropic; human for a person")
    nt.add_argument("--model", default="")
    nt.add_argument("--reviewer", default="", help="the person, or the bot that ran the review")
    nt.add_argument("--saw", default="all", help="all, or files with commas between them")
    nt.add_argument("--verdict", required=True, choices=reviews.VERDICTS)
    nt.add_argument("--commit", default="", help="the commit that was reviewed")
    iss = sub.add_parser("issues", help="open issues that suit you, from their list \"Who this suits\"")
    iss.add_argument("file", type=Path, help="issues as JSON, from gh api repos/OWNER/REPO/issues")
    iss.add_argument("--suits", choices=issues.LEVELS, default="", help="what you are; work for smaller ones is shown too, and a person sees all")
    iss.add_argument("--without", action="append", default=[], help="leave out issues with this need, such as \"run code\"")
    iss.add_argument("--all", action="store_true", help="also show issues that are assigned or look done")
    iss.add_argument("--format", choices=["text", "json"], default="text")
    a = p.parse_args(argv)
    with contextlib.suppress(ValueError, AttributeError):  # ValueError: not in the main thread
        # Leave through the front door, so that programs we started are ended too.
        signal.signal(signal.SIGTERM, lambda number, frame: sys.exit(128 + number))
    try:
        return globals()[f"_{a.command}"](a)
    except (ClaimError, CatalogError, reviews.NoteError, issues.IssueError, OSError, UnicodeDecodeError) as e:
        print(f"claim-check: {e}", file=sys.stderr)
        return 2


def _print(text: str) -> None:
    try:
        print(text, end="")
    except UnicodeEncodeError:
        # Escape only unprintable characters without changing the caller's stream.
        encoding = sys.stdout.encoding
        print(text.encode(encoding, "backslashreplace").decode(encoding), end="")


def _run(a) -> int:
    result = run_file(a.file, a.timeout)
    if a.format == "json":
        print(json.dumps(result, indent=2))
    else:
        _print((report.as_markdown if a.format == "markdown" else report.as_text)(result))
    return report.exit_code(result, a.strict)


def _list(a) -> int:
    for pack in load_catalog(tuple(a.pack)).packs.values():
        print(f"\n{pack.name}: {pack.description}")
        for i in pack.intents.values():
            print(f"  {i.id}  [{i.status}]{' (made of others)' if i.includes else ''}\n      {i.sentence}")
    return 0


def _start(a) -> int:
    catalog = load_catalog(tuple(a.pack))
    if not a.adapter:
        print(template(a.what, catalog, packs=[p.as_posix() for p in a.pack]), end="")
        return 0
    made = start_files(a.what, catalog, a.adapter, Path(), [p.as_posix() for p in a.pack])
    print("Made:", *made, sep="\n  ")
    print(f"Next: 1. In claims.toml, fill in each TODO and remove claims nobody asked for.\n"
          f"      2. In {made[1]}, call the real code.\n"
          f"      3. Run: claim-check run claims.toml")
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
    text = rest = i.sentence.lower()
    own = [t for t in terms if t not in catalog.packs["core"].terms]
    for term in own:
        rest = re.sub(rf"\b{re.escape(term)}\b", " ", rest)
    for term, meaning in terms.items():  # the pack goes first: in "request key" of payments, "request" is not the core term
        if re.search(rf"\b{re.escape(term)}\b", text if term in own else rest):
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
    found = suggest(_request(a.request), load_catalog(tuple(a.pack)))
    inside = {part for intent, _ in found for part in [*intent.includes, intent.whole]}
    found = [(intent, hits) for intent, hits in found if intent.id not in inside]
    for intent, hits in found:
        print(f"{intent.id}  (because of: {', '.join(hits)})\n    {intent.sentence}")
        if intent.includes:
            print(f"    It is made of {', '.join([*intent.includes, intent.whole])}, which you can also use on their own.")
    if not found:
        print("Nothing fits these words. Look through `claim-check list`. If nothing there is what was asked for, "
              "claim-check can't help with this request: use ordinary tests.")
        return 0
    print(f"\n{len(found)} suggested by word matching, so some won't fit and others are missing. Use one only if its "
          "sentence is what was asked for. Keep your own list too.")
    return 0


def _request(text: str) -> str:
    """The text itself, or what is in the file with that name."""
    try:
        is_file = Path(text).is_file()
    except (OSError, ValueError):  # too long, or with characters that no file name has
        is_file = False
    if not is_file:
        if re.fullmatch(r"(\S+|\S*[/\\][^\n]*)\.(md|markdown|txt|rst|toml|json|ya?ml)", text, re.I):
            raise ClaimError(f"no file called {text!r}")
        return text
    print(f"Reading the request from {text}\n")
    try:
        return Path(text).read_text("utf-8")
    except UnicodeDecodeError as e:
        raise ClaimError(f"{text} is not a UTF-8 text file") from e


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


def _reviews(a) -> int:
    rules = reviews.load_rules(a.rules)
    if a.each:
        if a.notes or a.comments or a.no_trailers or a.github_reviews or a.issue or a.author:
            raise reviews.NoteError("--each reads only commit messages: leave out --notes, --comments, --no-trailers, "
                                    "--github-reviews, --issue and --author")
        d = reviews.each(a.base, a.head, rules=rules, last=max(a.last, 0))
        out = {"text": reviews.each_as_text, "markdown": reviews.each_as_markdown, "badge": reviews.each_as_badge,
               "json": lambda d: json.dumps(d, indent=2) + "\n"}[a.format](d)
        _print(out)
        return 1 if a.strict and d["without_gaps"] < len(d["changes"]) else 0
    changes, found, problems, history = reviews.from_git(a.base, a.head, trailers=not a.no_trailers)
    for path in a.notes:
        notes, bad = reviews.find_notes(path.read_text(encoding="utf-8"), f"file {path.name}")
        found += notes
        problems += bad
    comments = _json(a.comments) if a.comments else []
    if a.comments:
        found += reviews.notes_from_comments(comments, problems, a.bots.split(","))
    if a.github_reviews:
        found += breadth.notes_from_reviews(_json(a.github_reviews), problems, a.bots.split(","))
    breadth.accept(comments, found)
    scored = reviews.score(changes, found, rules, history, problems)
    result = scored.to_dict()
    authors = {*map(breadth.author, a.author), *breadth.authors_in(reviews.messages(a.base, a.head))}
    wide = breadth.measure(scored, found, history, authors, breadth.issue_advice([_json(p) for p in a.issue]))
    result["gaps"] += [f"{left}." for left in wide["left_open"] if left.startswith("Issue #")]
    result["breadth"] = wide
    out = {"text": reviews.as_text, "markdown": reviews.as_markdown, "badge": reviews.as_badge,
           "json": lambda d: json.dumps(d, indent=2) + "\n"}[a.format](result)
    if a.format == "text":
        out = breadth.as_text(wide) + out
    elif a.format == "markdown":
        top = breadth.as_markdown(wide, reviews.commit_id(a.head), breadth.keep_lines(scored, found, history))
        out = out.replace(reviews.MARKER + "\n", f"{reviews.MARKER}\n{top}", 1)
    _print(out)
    return 1 if a.strict and result["gaps"] else 0


def _json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as e:
        raise reviews.NoteError(f"{path}: not JSON: {e}") from None


def _note(a) -> int:
    saw = tuple(p.strip().removeprefix("./") for p in a.saw.split(","))
    family = reviews.maker(a.family) or a.family.lower() or reviews.maker(a.model)
    note = reviews.Note(family, saw, a.verdict, a.model, a.reviewer.lower(), a.commit.lower())
    _print(reviews.format_note(note) + "\n")
    return 0


def _issues(a) -> int:
    try:
        data = json.loads(a.file.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as e:
        raise issues.IssueError(f"{a.file}: not JSON: {e}") from None
    rows = issues.choose(data, a.suits, tuple(a.without), a.all)
    known = {n.lower() for r in issues.choose(data, everything=True) for n in r.get("needs", [])}
    for need in a.without:
        if need.lower() not in known:
            print(f"claim-check: no issue lists the need {need!r}. Known: {'; '.join(sorted(known))}", file=sys.stderr)
    text = json.dumps(rows, indent=2) + "\n" if a.format == "json" else issues.as_text(rows)
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, "backslashreplace").decode(encoding), end="")
    return 0
