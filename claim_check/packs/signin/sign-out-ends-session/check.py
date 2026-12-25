from claim_check.core import equal
from claim_check.packs.signin.support import refused, session_for, start


def check(ctx, reset, sign_up, sign_in, who, sign_out):
    start(ctx, reset, sign_up)
    # Bo signs in first, then last, so "ends the newest session" is noticed too.
    for order in (("ann", "bo"), ("bo", "ann")):
        ctx.case()
        sessions = {name: session_for(ctx, sign_in, name) for name in order}
        for name in order:
            found = who.call(sessions[name])
            if not found.ok or not equal(found.value, name):
                ctx.fail(f"before signing out, the session of {name} belongs to {found.describe()}")
        done = sign_out.call(sessions["ann"])
        if not done.ok:
            ctx.fail(f"signing out ended with {done.describe()}")
        if not refused(who.call(sessions["ann"])):
            ctx.fail("the session still works after signing out")
        other = who.call(sessions["bo"])
        if not other.ok or not equal(other.value, "bo"):
            ctx.fail(f"when ann signed out, the session of bo gave {other.describe()}")
