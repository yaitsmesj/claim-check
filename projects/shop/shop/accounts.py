"""Accounts, sessions, password resets and private notes on orders."""
import hashlib
import hmac
import secrets
import sqlite3

COST = 2**4  # Low, so tests are quick. Use 2**14 or more for real accounts.


class Refused(Exception):
    """The person may not do this."""


class Accounts:
    def __init__(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.executescript("""
            create table users (name text primary key, salt blob, hash blob);
            create table sessions (token text primary key, name text);
            create table resets (code text primary key, name text);
            create table notes (id integer primary key, owner text, body text);
        """)

    @staticmethod
    def _hash(password, salt):
        return hashlib.scrypt(password.encode(), salt=salt, n=COST, r=8, p=1)

    def _set_password(self, name, password):
        salt = secrets.token_bytes(16)
        self.db.execute("insert or replace into users values (?, ?, ?)", (name, salt, self._hash(password, salt)))

    def sign_up(self, name, password):
        if self.db.execute("select 1 from users where name = ?", (name,)).fetchone():
            raise Refused("this name is taken")
        self._set_password(name, password)

    def sign_in(self, name, password):
        row = self.db.execute("select salt, hash from users where name = ?", (name,)).fetchone()
        if row is None or not hmac.compare_digest(row[1], self._hash(password, row[0])):
            raise Refused("wrong name or password")
        token = secrets.token_urlsafe(24)
        self.db.execute("insert into sessions values (?, ?)", (token, name))
        return token

    def who(self, token):
        row = self.db.execute("select name from sessions where token = ?", (token,)).fetchone()
        return row[0] if row else None

    def sign_out(self, token):
        self.db.execute("delete from sessions where token = ?", (token,))

    def start_reset(self, name):
        code = secrets.token_urlsafe(24)
        self.db.execute("insert into resets values (?, ?)", (code, name))
        return code

    def finish_reset(self, code, password):
        row = self.db.execute("select name from resets where code = ?", (code,)).fetchone()
        if row is None:
            raise Refused("this link was already used")
        self.db.execute("delete from resets where code = ?", (code,))
        self._set_password(row[0], password)
        self.db.execute("delete from sessions where name = ?", (row[0],))

    def save_note(self, token, body):
        name = self.who(token)
        if name is None:
            raise Refused("sign in first")
        return self.db.execute("insert into notes (owner, body) values (?, ?)", (name, body)).lastrowid

    def read_note(self, token, note):
        row = self.db.execute("select owner, body from notes where id = ?", (note,)).fetchone()
        if row is None or row[0] != self.who(token):
            raise Refused("not your note")
        return row[1]
