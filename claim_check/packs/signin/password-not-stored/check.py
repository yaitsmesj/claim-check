import base64
import hashlib

from claim_check.packs.signin.support import USERS, start


def forms(password):
    data = password.encode()
    yield "as it is", password
    yield "as base64", base64.b64encode(data).decode().rstrip("=")
    for kind in ("md5", "sha1", "sha256", "sha512"):
        digest = hashlib.new(kind, data).digest()
        yield f"as its {kind} with nothing added", digest.hex()
        yield f"as its {kind} with nothing added", base64.b64encode(digest).decode().rstrip("=")


def check(ctx, reset, sign_up, stored):
    start(ctx, reset, sign_up)
    data = stored.call()
    if not data.ok or not isinstance(data.value, str):
        ctx.cannot_run(f"stored must return one text, not {data.describe()}")
    if not all(name in data.value for name in USERS):
        ctx.cannot_run("the stored data doesn't contain the names that signed up, so it can't be all of it")
    for name, password in USERS.items():
        for how, text in forms(password):
            ctx.case()
            if text in data.value or text.upper() in data.value:
                ctx.fail(f"the password of {name} is in the stored data {how}")
