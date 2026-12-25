import random

from claim_check.core import equal
from claim_check.packs.signin.support import USERS, refused, session_for, start
from claim_check.steps import whole_number


def check(ctx, reset, sign_up, sign_in, who, sign_out, send_code, use_code, count, seed):
    whole_number(ctx, count, "count")
    r = random.Random(seed)
    start(ctx, reset, sign_up)
    passwords, sessions, ended, steps = dict(USERS), {}, set(), []
    for number in range(count):
        name = r.choice(["ann", "bo"])
        action = r.choice(["in", "in", "wrong", "out", "new password"])
        if action == "in":
            steps.append(f"{name} signs in")
            session = session_for(ctx, sign_in, name, passwords[name], f"{'; '.join(steps[-5:])}: this")
            if session in ended:
                ctx.fail(f"signing in gave a session that had ended before, after: {'; '.join(steps[-5:])}")
            sessions[session] = name
        elif action == "wrong":
            steps.append(f"someone guesses the password of {name}")
            if not refused(sign_in.call(name, f"wrong {number}")):
                ctx.fail(f"a wrong password was accepted, after: {'; '.join(steps[-5:])}")
        elif action == "out" and sessions:
            session = r.choice(sorted(sessions, key=str))
            steps.append(f"{sessions[session]} signs out")
            sign_out.call(session)
            ended.add(session)
            del sessions[session]
        elif action == "new password":
            steps.append(f"{name} chooses a new password")
            code = send_code.call(name)
            passwords[name] = f"New password {number}"
            if refused(code) or not use_code.call(code.value, passwords[name]).ok:
                ctx.fail(f"choosing a new password was refused, after: {'; '.join(steps[-5:])}")
            # Ending open sessions here is a choice. Forget the ones that ended.
            sessions = {s: n for s, n in sessions.items() if n != name or not refused(who.call(s))}
        for session in [*sessions, *ended]:
            ctx.case()
            found = who.call(session)
            wanted = sessions.get(session)
            if not (refused(found) if wanted is None else found.ok and equal(found.value, wanted)):
                ctx.fail(f"a session of {wanted or 'someone who signed out'} gave {found.describe()}, "
                         f"after: {'; '.join(steps[-5:])}")
    if len(ended) < 2:
        ctx.cannot_run("nobody signed out in this many operations; use a larger count")
