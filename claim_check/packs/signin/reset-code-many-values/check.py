import math

from claim_check.packs.signin.support import refused, start
from claim_check.steps import whole_number
from claim_check.targets import short

CODES = 300


def possible(codes):
    """How many codes the characters seen at each place allow. Only places that every code has count."""
    return math.prod(len(set(place)) for place in zip(*codes))


def check(ctx, reset, sign_up, send_code, digits):
    whole_number(ctx, digits, "digits")
    start(ctx, reset, sign_up)
    codes = []
    for n in range(1, CODES + 1):
        sent = send_code.call("ann")
        if refused(sent):
            ctx.cannot_run(f"request {n} for a reset code ended with {sent.describe()}; this check needs {CODES} codes")
        if type(sent.value) not in (str, int):
            ctx.cannot_run(f"send_code must return the code as a text or a whole number, not {short(sent.value)}")
        ctx.case()
        code = str(sent.value)
        if code in codes:
            ctx.fail(f"request {n} gave the same reset code as request {codes.index(code) + 1}: {short(code)}")
        codes.append(code)
    # Counted from the start and from the end: in "9-RESET" and "10-RESET" the word moves, but it doesn't change.
    found = min(possible(codes), possible([code[::-1] for code in codes]))
    if found < 10 ** digits:
        ctx.fail(f"reset codes of {len(codes[-1])} characters allow about as many codes as there are numbers with "
                 f"{len(str(found)) - 1} digits, not {digits}")
