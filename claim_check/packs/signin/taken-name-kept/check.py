from claim_check.core import equal
from claim_check.packs.signin.support import USERS, refused, session_for, start
from claim_check.targets import short

NAME, SECOND = "ann", "Another-horse 8"
# The last one is for a database that cuts long names: what is left is the first name and spaces.
SPELLINGS = ["ANN", "Ann", " ann", "ann ", "\uff41\uff4e\uff4e", "ann" + " " * 300 + "x"]


def check(ctx, reset, sign_up, sign_in, who, same_name):
    if not isinstance(same_name, list) or not all(isinstance(s, str) for s in same_name):
        ctx.cannot_run("same_name must be a list of texts")
    for name in dict.fromkeys([NAME, *SPELLINGS, *same_name]):
        start(ctx, reset, sign_up)
        sign_up.call(name, SECOND)  # An error is fine, and so is an answer that doesn't say the name is taken.
        after = f"after a second sign-up with {short(name, 40)}"
        ctx.case()
        session_for(ctx, sign_in, NAME, step=f"{after}, signing in as {NAME} with the first password")
        ctx.case()
        if not refused(sign_in.call(NAME, SECOND)):
            ctx.fail(f"{after}, the second password opens the account of {NAME}")
        ctx.case()
        session = sign_in.call(name, SECOND)
        if refused(session):
            continue
        if name in same_name:
            ctx.fail(f"{after}, there is a second account, but it must count as the name {NAME}")
        found = who.call(session.value)
        if found.ok and equal(found.value, NAME):
            ctx.fail(f"{after}, the second person gets a session of {NAME}")
