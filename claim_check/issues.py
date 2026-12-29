"""Issues that say who they suit: reads the short list "Who this suits" in an issue, and helps to choose one.

The format is in docs/pick-an-issue.md. It is advice for people and AI agents. Nothing here asks an AI anything.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

LEVELS = ("small model", "mid model", "top model", "person")
SIZES = ("small", "medium", "large")
# Who should look at the result. More can follow after a colon, such as "person: has built payments".
REVIEWERS = ("another model family", "person")
NOBODY = "nobody needed"
HEADING = re.compile(r"^#{1,6}[ \t]+who this suits(?:[ \t]*:)?[ \t#]*$", re.IGNORECASE)
END = re.compile(r"^(#{1,6}[ \t]|---[ \t]*$)")
LINE = re.compile(r"^ {0,3}[-*+][ \t]+\*\*([^*:]+)(?::\*\*|\*\*:)(.*)$")
FIELDS = ("suits", "needs", "size", "start with", "run", "watch out", "review by")


class IssueError(ValueError):
    """The file is not a list of issues."""


@dataclass
class Advice:
    """What an issue says about who it suits. `problems` lists what can't be read; the rest still counts."""
    suits: str = ""
    needs: list[str] = field(default_factory=list)
    size: str = ""
    start: list[str] = field(default_factory=list)
    run: list[str] = field(default_factory=list)
    watch_out: str = ""
    review: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _items(text: str) -> list[str]:
    return [item.strip() for item in text.split(";") if item.strip()]


def read_advice(body: str | None) -> Advice | None:
    """The advice in the text of an issue, or None when it has none."""
    lines = body.splitlines() if isinstance(body, str) else []
    start = next((n for n, line in enumerate(lines) if HEADING.match(line)), None)
    if start is None:
        return None
    values: dict[str, str] = {}
    a = Advice()
    for line in lines[start + 1:]:
        if END.match(line):
            break
        found = LINE.match(line)
        if not found:
            continue
        name, value = found[1].strip().lower(), found[2].strip()
        if name not in FIELDS:
            a.problems.append(f"unknown line {found[1].strip()!r}")
        elif name in values:
            a.problems.append(f"{name} is given twice")
        else:
            values[name] = value
    a.suits, a.size = values.get("suits", "").lower(), values.get("size", "").lower()
    a.needs, a.start = _items(values.get("needs", "")), _items(values.get("start with", ""))
    a.run = [] if values.get("run", "").lower() == "nothing to run" else _items(values.get("run", ""))
    a.watch_out = values.get("watch out", "")
    a.review = [] if values.get("review by", "").lower() == NOBODY else _items(values.get("review by", ""))
    a.problems += [f"{name} is missing" for name in FIELDS if not values.get(name)]
    if a.suits and a.suits not in LEVELS:
        a.problems.append(f"suits must be one of {', '.join(LEVELS)}, not {a.suits!r}")
    if a.size and a.size not in SIZES:
        a.problems.append(f"size must be one of {', '.join(SIZES)}, not {a.size!r}")
    for who in a.review:
        if who.partition(":")[0].strip().lower() not in REVIEWERS:
            a.problems.append(f"review by must start with {' or '.join(REVIEWERS)}, not {who!r}")
    return a


def choose(issues: list, suits: str = "", without: tuple[str, ...] = (), everything: bool = False) -> list[dict]:
    """One row for each open issue. `suits` keeps what that kind can do, so a mid model also sees what suits a small one,
    and a person sees all. `without` leaves out issues with exactly that need. Issues that are assigned or look done are
    left out unless `everything`."""
    if isinstance(issues, list) and issues and all(isinstance(page, list) for page in issues):
        issues = [i for page in issues for i in page]  # gh api --paginate --slurp gives one list per page
    if not isinstance(issues, list) or not all(isinstance(i, dict) and "number" in i for i in issues):
        raise IssueError("not a list of issues, as gh api repos/OWNER/REPO/issues gives them")
    rows = []
    for issue in issues:
        if issue.get("pull_request") or str(issue.get("state", "open")).lower() == "closed":
            continue
        labels = issue.get("labels") if isinstance(issue.get("labels"), list) else []
        labels = [str(l.get("name", "")) if isinstance(l, dict) else str(l) for l in labels]
        a = read_advice(issue.get("body"))
        state = "looks done" if "looks done" in labels else "assigned" if issue.get("assignees") else "not assigned"
        if state != "not assigned" and not everything:
            continue
        label = next((l.removeprefix("suits: ") for l in labels if l.startswith("suits: ")), "")
        level = a.suits if a else label
        if suits and level in LEVELS and LEVELS.index(level) > LEVELS.index(suits):
            continue
        if a and {n.lower() for n in a.needs} & {w.lower() for w in without}:
            continue
        if a and label and label != a.suits:
            a.problems.append(f"the label says {label}, the list says {a.suits or 'nothing'}")
        rows.append({"number": issue["number"], "title": str(issue.get("title", "")), "state": state, "labels": labels,
                     **({k: v for k, v in vars(a).items()} if a else {"problems": []})})
    return rows


def _plain(text: str) -> str:
    """Titles come from anyone, so no control characters reach the terminal."""
    return "".join(c if c.isprintable() else " " for c in text)


def as_text(rows: list[dict]) -> str:
    lines = []
    for r in rows:
        about = ", ".join(filter(None, [r.get("suits"), r.get("size"), *r.get("needs", [])]))
        note = "" if r["state"] == "not assigned" else f" ({r['state']})"
        lines += [f"#{r['number']} {r['title']}", f"    {about or 'has no list Who this suits'}{note}"]
        if r.get("review"):
            lines.append(f"    review by: {'; '.join(r['review'])}")
        lines += [f"    PROBLEM: {p}" for p in r["problems"]]
    n = len(rows)
    lines += ["", f"{n} issue{'' if n == 1 else 's'}. This is advice, not a rule. Read the issue and its comments before you start."]
    return "\n".join(_plain(line) for line in lines) + "\n"
