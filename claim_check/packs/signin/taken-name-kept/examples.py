from claim_check.packs.signin.support import Accounts

NAMES = ('reset', 'sign_up', 'sign_in', 'who')


class Polite(Accounts):
    """Never says that a name is taken, so nobody can find out who has an account."""

    def sign_up(self, *args):
        try:
            super().sign_up(*args)
        except PermissionError:
            pass


class OneSpelling(Accounts):
    """ANN and ann are one name, everywhere."""

    def sign_up(self, name, password):
        super().sign_up(name.strip().lower(), password)

    def sign_in(self, name, password):
        return super().sign_in(name.strip().lower(), password)


class Replaces(Accounts):
    """Saves the account without looking: insert or replace."""

    def sign_up(self, name, password):
        self.people[name] = self._hash(name, password)


class TwoRows(Accounts):
    """Adds a second row, and signing in looks for any row that fits."""

    def reset(self):
        super().reset()
        self.rows = []

    def sign_up(self, name, password):
        self.rows.append((name, password))

    def sign_in(self, name, password):
        if (name, password) not in self.rows:
            raise PermissionError("wrong name or password")
        self.people[name] = self._hash(name, password)
        return super().sign_in(name, password)


class LooksThenChanges(Accounts):
    """Looks for the name as it was typed, and changes the spelling only when it saves."""

    def __init__(self, change):
        self.change = change
        super().__init__()

    def sign_up(self, name, password):
        if name in self.people:
            raise PermissionError("this name is taken")
        name = self.change(name)
        self.people[name] = self._hash(name, password)


class SharedSession(Accounts):
    """Keeps two accounts, but writes the name in small letters in the session."""

    def who(self, session):
        name = super().who(session)
        return name and name.lower()


def good():
    yield "small system", Accounts().args(*NAMES)
    yield "doesn't say that the name is taken", Polite().args(*NAMES)
    yield "one name for each spelling", {**OneSpelling().args(*NAMES), "same_name": ["ANN", " ann", "Ann "]}


def bugs():
    yield "the second sign-up replaces the first", Replaces().args(*NAMES)
    yield "both passwords work", TwoRows().args(*NAMES)
    yield "small letters only when saving", LooksThenChanges(str.lower).args(*NAMES)
    yield "spaces removed only when saving", LooksThenChanges(str.strip).args(*NAMES)
    yield "full-width letters changed only when saving", LooksThenChanges(
        lambda name: __import__("unicodedata").normalize("NFKC", name)).args(*NAMES)
    yield "long names are cut when saving", LooksThenChanges(lambda name: name[:255].rstrip()).args(*NAMES)
    yield "two accounts share a session name", SharedSession().args(*NAMES)
    yield "ANN is a second account but must not be", {**Accounts().args(*NAMES), "same_name": ["ANN"]}
