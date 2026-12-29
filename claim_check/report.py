"""Turns results into something a person can read. Gaps are always shown."""
from __future__ import annotations

import re
from collections import Counter

from claim_check.core import COULD_NOT_RUN, FAILED, PASSED
from claim_check.reviews import _cell

MARK = {PASSED: "PASS", FAILED: "FAIL", COULD_NOT_RUN: "????"}


def one_line(text: str) -> str:
    """Errors and inputs can hold line breaks and terminal codes. As they are, they could look like a line of the report."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]", lambda m: repr(m.group())[1:-1], str(text))


def exit_code(report: dict, strict: bool = False) -> int:
    """0: every claim passed. 1: a claim failed. 2: something has no answer."""
    verdicts = [c["verdict"] for c in report["claims"]]
    if FAILED in verdicts:
        return 1
    if any(v != PASSED for v in verdicts) or not verdicts or (strict and report["no_check"]):
        return 2
    return 0


def headline(report: dict) -> str:
    n = Counter(c["verdict"] for c in report["claims"])
    bits = [f"{n[PASSED]} passed", f"{n[FAILED]} failed", f"{n[COULD_NOT_RUN]} could not run",
            f"{len(report['no_check'])} with no check", f"{len(report['left_to_you'])} left to you"]
    return ", ".join(bits)


def as_text(report: dict) -> str:
    lines = []
    if report["request"]:
        lines += ["Request: " + "\n         ".join(map(one_line, report["request"].strip().splitlines())), ""]
    for c in report["claims"]:
        lines.append(f"[{MARK[c['verdict']]}] {one_line(c['about'])}")
        lines.append(f"       {one_line(c['sentence'])}")
        if c["detail"]:
            lines.append(f"       -> {one_line(c['detail'])}")
        for p in c["parts"]:
            lines.append(f"       [{MARK[p['verdict']]}] {p['intent']} ({p['cases']} cases)")
        lines.append(f"       {c['intent']} v{c['version']}, {c['status']}, {c['cases']} cases, pack {c['pack']}; "
                     f"looked at {one_line('; '.join(c['touched'])) or 'nothing'}")
    lines += _tail(report, "", "", one_line)
    return "\n".join(lines + ["", headline(report)]) + "\n"


def as_markdown(report: dict) -> str:
    def sentence(text: str) -> str:  # it has `code` in it, where only | needs care
        return re.sub(r"(\\*)\|", lambda m: m.group(1) + (" " if m.group(1) else "") + "\\|", one_line(text))

    def cell(text: str) -> str:
        return _cell(one_line(text))

    lines = [f"**{headline(report)}**", ""]
    if report["claims"]:
        lines += ["| Result | Claim | What was checked |", "|---|---|---|"]
        for c in report["claims"]:
            detail = f"<br>{cell(c['detail'])}" if c["detail"] else ""
            lines.append(f"| {c['verdict']} | {cell(c['about'])} | {sentence(c['sentence'])}{detail} |")
    lines += _tail(report, "**", "**", cell)
    return "\n".join(lines) + "\n"


def _tail(report: dict, a: str, b: str, safe) -> list[str]:
    lines = []
    if report["no_check"]:
        lines += ["", f"{a}Nobody checked these (no check exists yet):{b}", *(f"- {safe(s)}" for s in report["no_check"])]
    if report["left_to_you"]:
        lines += ["", f"{a}These need a person to decide:{b}", *(f"- {safe(s)}" for s in report["left_to_you"])]
    return lines
