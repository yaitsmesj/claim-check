from claim_check.steps import do
from claim_check.targets import short


def check(ctx, receive, sign, messages):
    if len(messages) < 2 or len(messages) != len(set(messages)):
        ctx.cannot_run("messages needs at least two texts, all different")
    signatures = [do(ctx, sign, m, step="signing") for m in messages]
    for number, message in enumerate(messages):
        ctx.case()
        do(ctx, receive, message, signatures[number], step=f"the signed message {short(message)}")
        wrong = {"a changed message": (message + " ", signatures[number]),
                 "an empty signature": (message, ""),
                 "the signature of another message": (message, signatures[number - 1])}
        for what, args in wrong.items():
            result = receive.call(*args)
            if result.ok:
                ctx.fail(f"{what} was accepted for {short(message)}")
