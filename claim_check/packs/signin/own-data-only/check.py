from claim_check.core import equal
from claim_check.packs.signin.support import refused, session_for, start


def check(ctx, reset, sign_up, sign_in, save, read):
    start(ctx, reset, sign_up)
    sessions = {name: session_for(ctx, sign_in, name) for name in ("ann", "bo")}
    for owner, other in (("ann", "bo"), ("bo", "ann")):
        text = f"private text of {owner}"
        saved = save.call(sessions[owner], text)
        if not saved.ok:
            ctx.fail(f"saving as {owner} ended with {saved.describe()}")
        ctx.case()
        back = read.call(sessions[owner], saved.value)
        if not back.ok or not equal(back.value, text):
            ctx.fail(f"{owner} can't read their own text: {back.describe()}")
        visitors = (
            ("a visitor", "made-up-session"),
            ("a visitor with no session", None),
            ("a visitor with an empty text session", ""),
        )
        for who, session in ((other, sessions[other]), *visitors):
            ctx.case()
            seen = read.call(session, saved.value)
            if not refused(seen):
                ctx.fail(f"{who} could read what {owner} saved: {seen.describe()}")
