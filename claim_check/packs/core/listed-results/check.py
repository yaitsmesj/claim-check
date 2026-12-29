import copy
import math

from claim_check.core import equal
from claim_check.targets import short


def as_written(value, wanted) -> bool:
    """The same answer, apart from what a claims file can't write: a tuple, a set, or the last digits of a decimal."""
    if isinstance(value, float) and isinstance(wanted, float):
        return math.isclose(value, wanted, rel_tol=1e-9, abs_tol=1e-12)
    if isinstance(value, (set, frozenset)) and isinstance(wanted, list):
        return len(value) == len(wanted) and all(any(as_written(v, w) for v in value) for w in wanted)
    if isinstance(value, (list, tuple)) and isinstance(wanted, (list, tuple)):
        return len(value) == len(wanted) and all(map(as_written, value, wanted))
    if isinstance(value, dict) and isinstance(wanted, dict):
        return equal(set(value), set(wanted)) and all(as_written(v, wanted[k]) for k, v in value.items())
    return equal(value, wanted)


def check(ctx, target, examples, source):
    if not source.strip():
        ctx.cannot_run("source is empty: say where the results come from")
    if any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in examples):
        ctx.cannot_run("write examples as pairs: [[input, result], ...]")
    if not examples or all(equal(p[1], examples[0][1]) for p in examples):
        ctx.cannot_run("examples need at least two different results, or code that ignores its input would pass")
    unclear = ""
    for value, wanted in examples:
        ctx.case()
        wanted = None if wanted == "<none>" else wanted
        seen = target.call(copy.deepcopy(value))  # code may change its input, and the message shows the real one
        if seen.ok and equal(seen.value, wanted):
            continue
        gave = f"input {short(value)} gave {seen.describe()}, not {short(wanted)}"
        if not seen.ok or not as_written(seen.value, wanted):
            ctx.fail(f"{gave}. Source of that result: {source}")
        unclear = unclear or gave
    if unclear:
        ctx.cannot_run(f"{unclear}. A claims file can't write that difference: let the adapter return list(...), "
                       "sorted(...) or round(..., 6)")
