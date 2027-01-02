import base64
import itertools
import random
import uuid

from claim_check.packs.signin.support import Accounts

NAMES = ("reset", "sign_up", "send_code")
DIGITS = "0123456789"
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def system(make):
    """A small system whose reset codes come from `make`. The seed is fixed, so that the gate says the same each time."""
    rng, numbers = random.Random(7), itertools.count(1)

    class System(Accounts):
        def send_code(self, name):
            return make(rng, next(numbers))

    return System().args(*NAMES)


def text(rng, characters, length):
    return "".join(rng.choices(characters, k=length))


def good():
    yield "24 random bytes as text", system(lambda rng, n: base64.urlsafe_b64encode(rng.randbytes(24)).decode())
    yield "a random uuid", system(lambda rng, n: str(uuid.UUID(int=rng.getrandbits(128), version=4)))
    yield "a large number", system(lambda rng, n: rng.randrange(10**24))
    yield "8 random bytes, the last character has fewer values", system(
        lambda rng, n: base64.urlsafe_b64encode(rng.randbytes(8)).decode().rstrip("="))
    yield "six digits, and the claim asks for six", {**system(lambda rng, n: text(rng, DIGITS, 6)), "digits": 6}


def bugs():
    for name, make in [
        ("six digits", lambda rng, n: text(rng, DIGITS, 6)),
        ("six digits without the zeros in front", lambda rng, n: rng.randrange(10**6)),
        ("eight capital letters", lambda rng, n: text(rng, LETTERS.upper(), 8)),
        ("long, but only six digits change", lambda rng, n: f"RESET-2026-{text(rng, DIGITS, 6)}-ACCOUNT"),
        ("a counter in front of fixed words moves them", lambda rng, n: f"{n}-reset-the-password-of-your-account-now"),
        ("six digits written in base 64", lambda rng, n: base64.b64encode(text(rng, DIGITS, 6).encode()).decode()),
        ("the time in milliseconds", lambda rng, n: 1_767_343_680_000 + 7 * n),
        ("a uuid made from the time", lambda rng, n: str(uuid.UUID(fields=(0x5E3A1000 + 977 * n, 0xE7B1, 0x11F0, 0x9A, 0x3C, 0x0242AC120002)))),
        ("the same code for every request", lambda rng, n: "q8Jx2LmV0aZr7TnYc4Wd"),
        ("a hash of four digits", lambda rng, n: uuid.uuid5(uuid.NAMESPACE_URL, text(rng, DIGITS, 4)).hex),
    ]:
        yield name, system(make)


def missed():
    words = ["".join(w) for w in itertools.product("bdfgklmnprst", "aeiou", "bdgklmnprst", "aeiou")][::33]
    yield "a hash of six digits", system(lambda rng, n: uuid.uuid5(uuid.NAMESPACE_URL, text(rng, DIGITS, 6)).hex)
    yield "five words from a list of 100", system(lambda rng, n: "-".join(rng.choices(words, k=5)))
