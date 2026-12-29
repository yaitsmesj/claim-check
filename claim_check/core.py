"""The trusted core: what counts as equal, and what counts as a pass.

Keep this file short. If it is wrong, every report is wrong.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import asdict, dataclass, field, is_dataclass
from dataclasses import fields as fields_of

PASSED = "passed"
FAILED = "failed"
COULD_NOT_RUN = "could not run"
VERDICTS = (PASSED, FAILED, COULD_NOT_RUN)


class Failed(Exception):
    """A check found a case where the claim is false."""


class CouldNotRun(Exception):
    """The check could not reach an answer. This is never a pass."""


@dataclass
class Result:
    verdict: str
    detail: str = ""
    cases: int = 0
    touched: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.verdict not in VERDICTS:
            raise ValueError(f"unknown verdict: {self.verdict!r}")

    def to_dict(self) -> dict:
        return asdict(self)


def equal(a, b) -> bool:
    """Same type and same value, all the way down.

    1, 1.0 and True are three different values here. NaN equals NaN.
    """
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return a == b and math.copysign(1, a) == math.copysign(1, b)
    if isinstance(a, dict):
        return _same_members(a, b) and all(equal(v, b[k]) for k, v in a.items())
    if isinstance(a, (set, frozenset)):
        return _same_members(a, b)
    if isinstance(a, (list, tuple, deque)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if not a == b:
        return False
    return not is_dataclass(a) or all(equal(getattr(a, f.name), getattr(b, f.name)) for f in fields_of(a) if f.compare)


def _same_members(a, b) -> bool:
    """The same keys or members, also by type, because 1 == True in Python."""
    others = {k: k for k in b}
    return len(a) == len(b) and all(k in others and equal(k, others[k]) for k in a)


class Context:
    """Handed to every check. Counts cases, so that 'nothing was tried' can't pass."""

    def __init__(self) -> None:
        self.cases = 0

    def case(self) -> None:
        self.cases += 1

    def fail(self, message: str):
        raise Failed(message)

    def cannot_run(self, message: str):
        raise CouldNotRun(message)


def judge(check, args: dict) -> Result:
    """Run one check and turn what happened into a verdict.

    Only one path leads to a pass: the check returned normally after at least one case.
    """
    context = Context()
    try:
        check(context, **args)
    except Failed as e:
        return Result(FAILED, str(e), context.cases)
    except CouldNotRun as e:
        return Result(COULD_NOT_RUN, str(e), context.cases)
    except Exception as e:  # a bug in the check itself is not a pass
        return Result(COULD_NOT_RUN, f"the check itself broke: {type(e).__name__}: {e}", context.cases)
    if context.cases < 1:
        return Result(COULD_NOT_RUN, "the check finished without trying anything", 0)
    return Result(PASSED, "", context.cases)


def combine(results: list[Result]) -> str:
    """The verdict for several results together: a pass needs every one to pass."""
    verdicts = [r.verdict for r in results]
    if FAILED in verdicts:
        return FAILED
    if not verdicts or COULD_NOT_RUN in verdicts:
        return COULD_NOT_RUN
    return PASSED
