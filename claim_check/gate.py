"""The entry rules for the library: an intent must be well defined, and its check must catch planted bugs."""
from __future__ import annotations

from claim_check.catalog import Catalog, Intent, lint, load_examples, load_plain_words
from claim_check.core import COULD_NOT_RUN, FAILED, PASSED
from claim_check.runner import run_intent

MIN_GOOD, MIN_BUGS = 2, 3


def gate(intent: Intent, catalog: Catalog) -> tuple[list[str], dict]:
    """Returns the problems found and the counts of good examples and planted bugs."""
    problems = lint(intent, catalog, catalog.terms_for(intent.id), load_plain_words())
    counts = {"good": 0, "bugs": 0, "caught": 0, "missed": 0}
    if problems:
        return problems, counts
    examples = load_examples(intent)
    # Examples are run one at a time, because some of them start a server and stop it afterwards.
    for name, args in examples.good():
        counts["good"] += 1
        first, second = (run_intent(intent, args, catalog)[0] for _ in range(2))
        if first.verdict != PASSED:
            problems.append(f"good example {name!r}: {first.verdict}: {first.detail}")
        if (first.verdict, first.detail, first.cases) != (second.verdict, second.detail, second.cases):
            problems.append(f"good example {name!r}: two runs gave different answers")
    for name, args in examples.bugs():
        counts["bugs"] += 1
        result = run_intent(intent, args, catalog)[0]
        # A bug is caught when the check refuses to pass it. "Could not run" counts when the check
        # itself reached that answer; a crash in the check, or a check that isn't connected, does not.
        broke = result.detail.startswith("the check itself broke") or result.detail.startswith("not connected")
        if result.verdict == FAILED or (result.verdict == COULD_NOT_RUN and not broke):
            counts["caught"] += 1
        else:
            problems.append(f"planted bug {name!r} was not caught: {result.verdict}: {result.detail}")
    # Bugs that slip through, and that nobody has fixed yet. Once the check catches one, it belongs in bugs().
    for name, args in getattr(examples, "missed", list)():
        counts["missed"] += 1
        result = run_intent(intent, args, catalog)[0]
        if result.verdict == FAILED:
            problems.append(f"missed bug {name!r} is caught now: move it from missed() to bugs()")
        elif result.verdict != PASSED:
            problems.append(f"missed bug {name!r}: {result.verdict}: {result.detail}")
    if counts["good"] < MIN_GOOD:
        problems.append(f"needs at least {MIN_GOOD} good examples")
    if counts["bugs"] < MIN_BUGS:
        problems.append(f"needs at least {MIN_BUGS} planted bugs")
    return problems, counts
