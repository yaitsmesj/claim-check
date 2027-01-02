"""Ways to call the code a claim is about: a Python function, a command, or a website."""
from __future__ import annotations

import atexit
import collections.abc
import contextlib
import hashlib
import importlib
import inspect
import io
import json
import logging
import math
import os
import subprocess
import sys
import tempfile
import types
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from claim_check.core import CouldNotRun


class BadTarget(CouldNotRun):
    """The target can't be found, is written wrongly, or stopped answering."""


@dataclass
class Outcome:
    """What happened in one call. `errors` is empty when the call ended normally."""

    value: object = None
    errors: tuple[str, ...] = ()
    message: str = ""
    printed: str = ""

    @property
    def ok(self) -> bool:
        return not self.errors

    def describe(self) -> str:
        return short(self.value) if self.ok else f"{self.errors[0]}: {self.message}"[:300]


def short(value, limit: int = 200) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "..."


@dataclass
class Target:
    name: str = ""
    touched: str = ""

    def call(self, *args, env: dict | None = None) -> Outcome:
        raise NotImplementedError


def _set(env: dict) -> None:
    for k, v in env.items():
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


@contextlib.contextmanager
def _environment(env: dict | None):
    """Set variables for one call and put them back afterwards. A value of None removes the variable."""
    env = env or {}
    before = {k: os.environ.get(k) for k in env}
    _set(env)
    try:
        yield
    finally:
        _set(before)


OUTPUT = None  # The worker sets a file here, so that what is printed just before the program ends is not lost.


@contextlib.contextmanager
def _output():
    """What is printed during a call: also by a logger that kept the first sys.stderr, or by a program that is started."""
    out, saved = io.StringIO(), []

    def flush():
        for stream in (sys.__stdout__, sys.__stderr__):
            with contextlib.suppress(AttributeError, OSError, ValueError):  # there may be none, or it is closed
                stream.flush()

    file = open(OUTPUT, "w+b") if OUTPUT else tempfile.TemporaryFile()
    with file as raw, contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        flush()
        try:
            with contextlib.suppress(OSError):
                for number in (1, 2):
                    saved.append((number, os.dup(number)))
                    os.dup2(raw.fileno(), number)
            yield out
        finally:
            flush()
            for number, copy in saved:
                os.dup2(copy, number)
                os.close(copy)
            raw.seek(0)
            out.write(raw.read().decode("utf-8", "replace"))
            raw.truncate(0)


# A call that returns one of these has not run the code yet, so an error in it would go unnoticed.
LATER = (types.GeneratorType, collections.abc.Awaitable, collections.abc.AsyncGenerator, map, filter, zip)


def _finished(value, name: str):
    if isinstance(value, collections.abc.Awaitable):
        with contextlib.suppress(AttributeError):
            value.close()
        raise BadTarget(f"{name} is async, so calling it runs nothing. Point to a function that uses asyncio.run(...)")
    if isinstance(value, LATER) or type(value).__module__ == "itertools":
        raise BadTarget(f"{name} returned a {type(value).__name__}, which runs only when it is read. Point to a function "
                        "that returns list(...) of it")
    return value


@dataclass
class PythonTarget(Target):
    function: object = None

    @classmethod
    def find(cls, spec: str) -> "PythonTarget":
        module_name, _, path = spec.partition(":")
        if not module_name or not path:
            raise BadTarget(f"write python targets as python:module:function, not {spec!r}")
        try:
            thing = importlib.import_module(module_name)
            for part in path.split("."):
                thing = getattr(thing, part)
        except Exception as e:
            raise BadTarget(f"can't load {spec}: {type(e).__name__}: {e}") from e
        if not callable(thing):
            raise BadTarget(f"{spec} is not something that can be called")
        return cls(f"python:{spec}", _where(thing), thing)

    def call(self, *args, env=None) -> Outcome:
        root = logging.getLogger()
        level = root.level
        with _output() as out:
            handler = logging.StreamHandler(out)
            root.addHandler(handler)
            root.setLevel(logging.DEBUG)
            try:
                with _environment(env):
                    result = Outcome(self.function(*args))
            except (Exception, SystemExit) as e:
                names = tuple(c.__name__ for c in type(e).__mro__ if c not in (object, BaseException, Exception))
                result = Outcome(None, names or ("Exception",), str(e))
            finally:
                root.removeHandler(handler)
                root.setLevel(level)
        result.printed = out.getvalue()
        _finished(result.value, self.name)
        return result


def _where(thing) -> str:
    """File, line and a fingerprint of the exact source, so a report says what it looked at."""
    try:
        thing = inspect.unwrap(thing)
        source, line = inspect.getsourcelines(thing)
        path = os.path.relpath(inspect.getsourcefile(thing))
        return f"{path}:{line} ({hashlib.sha256(''.join(source).encode()).hexdigest()[:12]})"
    except (TypeError, OSError, ValueError):
        return f"{getattr(thing, '__module__', '?')}.{getattr(thing, '__qualname__', '?')} (no source)"


@dataclass
class CommandTarget(Target):
    """Runs a program. The input goes to stdin and the value is what it prints on stdout.

    With json=True the input is written as JSON and the output is read as JSON.
    """

    command: list[str] = field(default_factory=list)
    json: bool = False
    timeout: float = 20

    def call(self, *args, env=None) -> Outcome:
        if self.json:
            stdin = json.dumps(args[0] if len(args) == 1 else list(args)).encode()
        elif len(args) > 1:
            raise BadTarget("a command that takes several inputs needs json = true")
        else:
            value = args[0] if args else ""
            if not isinstance(value, (str, bytes)):
                raise BadTarget(f"this command takes text, so {short(value)} needs json = true")
            stdin = value if isinstance(value, bytes) else value.encode("utf-8", "surrogatepass")
        with _environment(env):
            try:
                done = subprocess.run(self.command, input=stdin, capture_output=True, timeout=self.timeout)
            except subprocess.TimeoutExpired:
                return Outcome(None, ("timeout",), f"no answer after {self.timeout} seconds")
            except OSError as e:
                raise BadTarget(f"can't start {self.command}: {e}") from e
        try:
            out = value = done.stdout.decode("utf-8")
        except UnicodeDecodeError:  # not text: the bytes themselves, so that two different answers stay different
            out, value = done.stdout.decode("utf-8", "replace"), done.stdout
        err = done.stderr.decode("utf-8", "replace")
        if done.returncode in (126, 127):
            raise BadTarget(f"can't start {self.command}: {err.strip()[:200]}")
        if done.returncode < 0:
            return Outcome(value, (f"signal {-done.returncode}",), err.strip()[:300], out + err)
        if done.returncode:
            return Outcome(value, (f"exit {done.returncode}",), err.strip()[:300], out + err)
        if self.json:
            try:
                return Outcome(json.loads(done.stdout.decode("utf-8")), printed=out + err)
            except ValueError as e:
                return Outcome(value, ("output is not JSON",), str(e), out + err)
        return Outcome(value, printed=out + err)


_sessions: dict[tuple, subprocess.Popen] = {}


@dataclass
class SessionTarget(Target):
    """One named action of a program that stays running, so it can keep state between calls.

    Works from any language. The program reads one line of JSON, {"call": name, "args": [...]}, and
    answers with one line: {"value": ...} or {"error": "name", "message": "..."}.
    """

    command: tuple[str, ...] = ()
    action: str = ""

    def call(self, *args, env=None) -> Outcome:
        if env:
            raise BadTarget("a session can't be given environment variables after it has started")
        process = _sessions.get(self.command)
        if process is None or process.poll() is not None:
            try:
                process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            except OSError as e:
                raise BadTarget(f"can't start {self.name}: {e}") from e
            _sessions[self.command] = process
            atexit.register(process.kill)
        # The time limit for the whole claim also covers a session that never answers.
        try:
            process.stdin.write(json.dumps({"call": self.action, "args": list(args)}).encode() + b"\n")
            process.stdin.flush()
        except OSError as e:
            raise BadTarget(f"{self.name} stopped: {e}") from e
        line = process.stdout.readline()
        try:
            answer = json.loads(line)
        except ValueError as e:
            raise BadTarget(f"{self.name} answered {short(line)}, which is not a line of JSON") from e
        if isinstance(answer, dict) and "error" in answer:
            return Outcome(None, (str(answer["error"]),), str(answer.get("message", "")))
        if not isinstance(answer, dict) or "value" not in answer:
            raise BadTarget(f"{self.name} must answer with value or error, not {short(answer)}")
        return Outcome(answer["value"])


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


@dataclass
class WebTarget(Target):
    """A website. The value is a dict with status, location and body. Redirects are not followed.

    With `form`, it sends that table as an HTML form (POST), and the value also has `cookies`: each Set-Cookie line. They are left
    out of other answers, because a new cookie in each answer would make two equal pages look different.
    """

    base: str = ""

    def call(self, path="/", headers=None, env=None, form=None) -> Outcome:
        data = None if form is None else urllib.parse.urlencode(form).encode()
        request = urllib.request.Request(self.base.rstrip("/") + path, data, headers or {})
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            response = opener.open(request, timeout=20)
        except urllib.error.HTTPError as e:
            response = e
        except (OSError, ValueError) as e:
            raise BadTarget(f"can't reach {self.base}: {e}") from e
        with response:
            answer = {
                "status": response.status if hasattr(response, "status") else response.code,
                "location": response.headers.get("Location", ""),
                "body": response.read(1_000_000).decode("utf-8", "replace"),
            }
            if form is not None:
                answer["cookies"] = response.headers.get_all("Set-Cookie") or []
            return Outcome(answer)


SABOTAGE_VALUE = "<<sabotaged by claim-check>>"


@dataclass
class Sabotaged(Target):
    """Stands in for a real target and gives wrong answers on purpose.

    If a claim still passes with this in place, the check is not really looking at the code.
    """

    how: str = "junk"
    real: Target | None = None
    count: int = 0

    def call(self, *args, env=None, **kwargs) -> Outcome:
        self.count += 1
        if self.how == "junk":
            return Outcome(SABOTAGE_VALUE)
        if self.how == "raise":
            return Outcome(None, ("SabotageError",), "raised on purpose")
        if self.how == "echo":
            return Outcome(list(args), printed=repr(args))
        if self.how == "counter":
            return Outcome(self.count)
        if self.how == "open":
            return Outcome({"status": 200, "location": "", "body": "open", "cookies": []})
        if self.how == "changes":
            for value in args:
                value.append(SABOTAGE_VALUE) if isinstance(value, list) else value.update({SABOTAGE_VALUE: 1})
            return Outcome(None)
        raise BadTarget(f"unknown kind of sabotage: {self.how}")


def make_target(spec) -> Target:
    """Turn what is written in a claims file into something that can be called."""
    if isinstance(spec, Target):
        return spec
    if callable(spec):
        return PythonTarget(getattr(spec, "__name__", "function"), _where(spec), spec)
    if isinstance(spec, dict) and isinstance(spec.get("command"), list) and spec["command"]:
        extra = set(spec) - {"command", "json", "timeout"}
        if extra:
            raise BadTarget(f"unknown keys in command target: {sorted(extra)}")
        command, timeout = [str(part) for part in spec["command"]], spec.get("timeout", 20)
        if type(timeout) not in (int, float) or not 0 < timeout < math.inf:
            raise BadTarget(f"timeout must be a number of seconds above 0, not {short(timeout)}")
        if type(spec.get("json", False)) is not bool:
            raise BadTarget(f"json must be true or false, not {short(spec['json'])}")
        return CommandTarget(" ".join(command), "command: " + " ".join(command), command,
                             spec.get("json", False), float(timeout))
    if isinstance(spec, dict) and isinstance(spec.get("session"), list) and spec["session"]:
        if set(spec) != {"session", "call"} or not isinstance(spec["call"], str):
            raise BadTarget("write a session target as { session = [...], call = \"name\" }")
        command = tuple(str(part) for part in spec["session"])
        name = f"{' '.join(command)} -> {spec['call']}"
        return SessionTarget(name, "session: " + name, command, spec["call"])
    if isinstance(spec, dict) and set(spec) == {"start"} and str(spec["start"]).startswith("python:"):
        starter = PythonTarget.find(spec["start"][len("python:"):])
        address = starter.call()
        if not address.ok or not str(address.value).startswith(("http://", "https://")):
            raise BadTarget(f"{spec['start']} must start the site and return its address, not {address.describe()}")
        return WebTarget(spec["start"], starter.touched, address.value)
    if isinstance(spec, str) and spec.startswith("python:"):
        return PythonTarget.find(spec[len("python:"):])
    if isinstance(spec, str) and spec.startswith(("http://", "https://")):
        return WebTarget(spec, spec, spec)
    raise BadTarget(f"don't know how to call {short(spec)}; use python:module:function, "
                    "{ command = [...] }, { session = [...], call = \"name\" }, a web address or { start = \"python:module:function\" }")
