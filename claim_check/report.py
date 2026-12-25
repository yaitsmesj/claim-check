"""Turns results into something a person can read. Gaps are always shown."""
from __future__ import annotations

from collections import Counter

from claim_check.core import COULD_NOT_RUN, FAILED, PASSED

MARK = {PASSED: "PASS", FAILED: "FAIL", COULD_NOT_RUN: "????"}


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
        lines += [f"Request: {report['request']}", ""]
    for c in report["claims"]:
        lines.append(f"[{MARK[c['verdict']]}] {c['about']}")
        lines.append(f"       {c['sentence']}")
        if c["detail"]:
            lines.append(f"       -> {c['detail']}")
        for p in c["parts"]:
            lines.append(f"       [{MARK[p['verdict']]}] {p['intent']} ({p['cases']} cases)")
        lines.append(f"       {c['intent']} v{c['version']}, {c['status']}, {c['cases']} cases, pack {c['pack']}; "
                     f"looked at {'; '.join(c['touched']) or 'nothing'}")
    lines += _tail(report, "", "")
    return "\n".join(lines + ["", headline(report)]) + "\n"


def as_markdown(report: dict) -> str:
    def cell(text: str) -> str:
        return text.replace("|", "\\|").replace("\n", " ")

    lines = [f"**{headline(report)}**", ""]
    if report["claims"]:
        lines += ["| Result | Claim | What was checked |", "|---|---|---|"]
        for c in report["claims"]:
            detail = f"<br>{cell(c['detail'])}" if c["detail"] else ""
            lines.append(f"| {c['verdict']} | {cell(c['about'])} | {cell(c['sentence'])}{detail} |")
    lines += _tail(report, "**", "**")
    return "\n".join(lines) + "\n"


def _tail(report: dict, a: str, b: str) -> list[str]:
    lines = []
    if report["no_check"]:
        lines += ["", f"{a}Nobody checked these (no check exists yet):{b}", *(f"- {s}" for s in report["no_check"])]
    if report["left_to_you"]:
        lines += ["", f"{a}These need a person to decide:{b}", *(f"- {s}" for s in report["left_to_you"])]
    return lines
