import hashlib
import hmac

KEY = b"test key"
MESSAGES = {"messages": ['{"paid": 500}', '{"paid": 700}']}


def sign(message):
    return hmac.new(KEY, message.encode(), hashlib.sha256).hexdigest()


def receive(message, signature):
    if not hmac.compare_digest(sign(message), signature):
        raise PermissionError("wrong signature")
    return "ok"


def careless(rule):
    def handler(message, signature):
        if not rule(message, signature):
            raise PermissionError("wrong signature")
        return "ok"

    return handler


def good():
    yield "hmac", {"receive": receive, "sign": sign, **MESSAGES}
    yield "plain comparison", {"receive": careless(lambda m, s: s == sign(m)), "sign": sign, **MESSAGES}


def bugs():
    yield "not checked", {"receive": careless(lambda m, s: True), "sign": sign, **MESSAGES}
    yield "missing is fine", {"receive": careless(lambda m, s: not s or s == sign(m)), "sign": sign, **MESSAGES}
    yield "any signature is fine", {"receive": careless(lambda m, s: len(s) == 64), "sign": sign, **MESSAGES}
    yield "spaces removed first", {"receive": careless(lambda m, s: s == sign(m.strip())), "sign": sign, **MESSAGES}
    yield "refuses everything", {"receive": careless(lambda m, s: False), "sign": sign, **MESSAGES}
