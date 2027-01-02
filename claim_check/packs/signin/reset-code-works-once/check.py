from claim_check.packs.signin.support import USERS, refused, session_for, start


def check(ctx, reset, sign_up, sign_in, send_code, use_code):
    start(ctx, reset, sign_up)
    sent = send_code.call("ann")
    if refused(sent):
        ctx.fail(f"sending a reset code ended with {sent.describe()}")
    ctx.case()
    later = send_code.call("bo")
    if refused(later):
        ctx.fail(f"sending a reset code to bo ended with {later.describe()}")
    ctx.case()
    used = use_code.call(sent.value, "New-password 1")
    if not used.ok or used.value is False:
        ctx.fail(f"the first use of the code ended with {used.describe()}")
    session_for(ctx, sign_in, "ann", "New-password 1", "signing in with the new password")
    ctx.case()
    if not refused(sign_in.call("ann", USERS["ann"])):
        ctx.fail("the old password still works")
    ctx.case()
    session_for(ctx, sign_in, "bo", step="after ann chose a new password, signing in as bo")
    ctx.case()
    use_code.call(sent.value, "New-password 2")
    if not refused(sign_in.call("ann", "New-password 2")):
        ctx.fail("the reset code worked a second time")
    session_for(ctx, sign_in, "ann", "New-password 1", "after a second try with the code, signing in with the new password")
    ctx.case()
    use_code.call("made-up-code", "New-password 3")
    if any(not refused(sign_in.call(name, "New-password 3")) for name in USERS):
        ctx.fail("a made-up reset code was accepted")
