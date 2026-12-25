from claim_check.core import equal
from claim_check.packs.signin.support import USERS, refused, session_for, start
from claim_check.targets import short


def check(ctx, reset, sign_up, sign_in, who):
    start(ctx, reset, sign_up)
    sessions = {name: session_for(ctx, sign_in, name) for name in USERS}
    for name, password in USERS.items():
        ctx.case()
        found = who.call(sessions[name])
        if not found.ok or not equal(found.value, name):
            ctx.fail(f"{name} signed in, but the session belongs to {found.describe()}")
        others = {"an empty text": "", "capital letters": password.upper(), "a space after it": password + " ",
                  "its last character missing": password[:-1], "another last character": password[:-1] + "2",
                  "the password of another user": next(p for p in USERS.values() if p != password)}
        for what, other in others.items():
            ctx.case()
            if not refused(sign_in.call(name, other)):
                ctx.fail(f"{name} could sign in with {what} instead of the password ({len(password)} characters)")
    ctx.case()
    if not refused(sign_in.call("nobody", USERS["ann"])):
        ctx.fail("an unknown name could sign in")
