import base64
import logging
import subprocess
import sys

INPUTS = {"inputs": [{"user": "ann", "password": "SECRET"}]}


def sign_in(d):
    logging.getLogger("app").info("sign-in for %s", d["user"])
    return {"user": d["user"]}


def logs_it(d):
    logging.getLogger("app").info("sign-in %s", d)


def raises_it(d):
    raise ValueError(f"wrong password {d['password']}")


def good():
    yield "logs only the name", {"target": sign_in, **INPUTS}
    yield "reports the length", {"target": lambda d: len(d["password"]), **INPUTS}


def bugs():
    yield "in the log", {"target": logs_it, **INPUTS}
    yield "in the error", {"target": raises_it, **INPUTS}
    yield "printed", {"target": lambda d: print(d["password"]), **INPUTS}
    yield "returned", {"target": lambda d: d, **INPUTS}
    yield "hidden as base64", {"target": lambda d: base64.b64encode(d["password"].encode()).decode(), **INPUTS}
    yield "printed by another program", {"target": lambda d: subprocess.run(
        [sys.executable, "-c", "import sys; print(sys.argv[1])", d["password"]]).returncode, **INPUTS}
