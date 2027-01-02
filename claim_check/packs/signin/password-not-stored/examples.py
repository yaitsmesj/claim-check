from claim_check.packs.signin.support import Accounts

NAMES = ("reset", "sign_up", "stored")


def good():
    yield "name added before hashing", Accounts().args(*NAMES)

    class Slow(Accounts):
        def _hash(self, name, password):
            import hashlib
            return hashlib.scrypt(password.encode(), salt=name.encode(), n=16, r=1, p=1).hex()

    yield "made for passwords", Slow().args(*NAMES)


def bugs():
    for bug in ["stored as it is", "stored as base64", "direct hash"]:
        yield bug, Accounts(bug).args(*NAMES)

    class Sha512(Accounts):
        def _hash(self, name, password):
            import hashlib
            return hashlib.sha512(password.encode()).hexdigest()

    yield "a direct sha512", Sha512().args(*NAMES)
