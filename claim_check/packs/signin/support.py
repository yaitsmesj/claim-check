"""A pretend account system with switches for planting bugs, and helpers for the checks of this pack."""
import hashlib
import itertools

from claim_check.targets import short

LONG = "long-" + "x" * 94 + "1"  # 100 characters: some password functions silently stop reading at 72
USERS = {"ann": "Correct-horse 7", "bo": LONG}


def refused(result) -> bool:
    return not result.ok or result.value is None or result.value is False


def start(ctx, reset, sign_up):
    for target, args, step in [(reset, (), "reset"), *((sign_up, u, f"signing up {u[0]}") for u in USERS.items())]:
        result = target.call(*args)
        if not result.ok:
            ctx.fail(f"{step} ended with {result.describe()}")


def session_for(ctx, sign_in, name, password=None, step=None):
    result = sign_in.call(name, USERS[name] if password is None else password)
    if refused(result):
        ctx.fail(f"{step or 'signing in with the password of ' + name} was refused: {result.describe()}")
    return result.value


class Accounts:
    def __init__(self, bug=""):
        self.bug = bug
        self.reset()

    def reset(self):
        self.people, self.sessions, self.codes, self.notes = {}, {}, {}, {}
        self.numbers = itertools.count(1)

    def _hash(self, name, password):
        if self.bug == "capitals ignored":
            password = password.lower()
        if self.bug == "stops at 72":
            password = password[:72]
        if self.bug == "spaces removed":
            password = password.strip()
        if self.bug == "stored as it is":
            return password
        if self.bug == "stored as base64":
            return __import__("base64").b64encode(password.encode()).decode()
        if self.bug == "direct hash":
            return hashlib.sha256(password.encode()).hexdigest()
        return hashlib.sha256(f"{name}:{password}".encode()).hexdigest()

    def sign_up(self, name, password):
        if name in self.people:
            raise PermissionError("this name is taken")
        self.people[name] = self._hash(name, password)

    def sign_in(self, name, password):
        if self.people.get(name) != self._hash(name, password):
            raise PermissionError("wrong name or password")
        session = f"s{name}" if self.bug == "one session for each user" else f"s{next(self.numbers)}"
        self.sessions[session] = name
        return session

    def who(self, session):
        if self.bug == "always the last user" and session in self.sessions:
            return list(self.sessions.values())[-1]
        return self.sessions.get(session)

    def sign_out(self, session):
        if self.bug == "sign-out does nothing":
            return
        if self.bug == "signs everyone out":
            self.sessions.clear()
        self.sessions.pop(session, None)

    def send_code(self, name):
        code = f"c{next(self.numbers)}"
        self.codes[code] = name
        return code

    def use_code(self, code, password):
        name = self.codes.get(code) if self.bug == "code works again" else self.codes.pop(code, None)
        if name is None:
            raise PermissionError("unknown code")
        if self.bug == "changes everyone":
            self.people = {n: self._hash(n, password) for n in self.people}
        if self.bug != "new password not saved":
            self.people[name] = self._hash(name, password)
        if self.bug != "sessions stay open":
            self.sessions = {s: n for s, n in self.sessions.items() if n != name}

    def save(self, session, text):
        if session not in self.sessions:
            raise PermissionError
        note = next(self.numbers)
        self.notes[note] = (self.sessions[session], text)
        return note

    def read(self, session, note):
        owner, text = self.notes[note]
        asking = self.sessions.get(session)
        allowed = {"any user can read": asking is not None, "anyone can read": True, "nobody can read": False}
        return text if allowed.get(self.bug, asking == owner) else None

    def stored(self):
        return repr(self.people)

    def args(self, *names):
        return {n: getattr(self, n) for n in names}
