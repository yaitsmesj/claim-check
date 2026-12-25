"""Points the library at published packages, to see how much work each one takes and what comes out.

Needs: pip install pyyaml tomli-w tomlkit orjson ujson simplejson msgpack xmltodict cachetools cachelib
diskcache tenacity backoff python-dotenv; and, in the folder named by NODE_LIBS, npm install node-cache
lru-cache memory-cache.
"""
import base64
import configparser
import csv
import html
import io
import json
import os
import plistlib
import shlex
import shutil
import sys
import tempfile
import time
import tomllib
import urllib.parse
from pathlib import Path

import backoff
import cachelib.simple
import cachetools
import diskcache
import dotenv
import msgpack
import orjson
import simplejson
import tenacity
import tomli_w
import tomlkit
import ujson
import xmltodict
import yaml

from claim_check.catalog import load_catalog
from claim_check.runner import run_intent

HERE = Path(__file__).parent
TEXT = {"generate": "text", "count": 300, "seed": 1}
JSON = {"generate": "json", "count": 300, "seed": 1}
OBJECTS = {"generate": "json-objects", "count": 300, "seed": 1}
RECORDS = {"generate": "text-records", "count": 300, "seed": 1}
clock = [1_000_000.0]
real_time = time.time


def trip(write, read, inputs):
    return "core/round-trip-equal", {"write": write, "read": read, "inputs": inputs}


def calm(target, errors, inputs=TEXT):
    return "core/only-listed-errors", {"target": target, "allowed": errors, "inputs": inputs}


def parses(target, kind, inputs):
    return "core/output-parses", {"target": target, "format": kind, "inputs": inputs}


def write_csv(d):
    out = io.StringIO()
    csv.writer(out).writerows(d.items())
    return out.getvalue()


def write_ini(d):
    c = configparser.ConfigParser(interpolation=None)
    c["main"] = d
    out = io.StringIO()
    c.write(out)
    return out.getvalue()


def read_ini(s):
    c = configparser.ConfigParser(interpolation=None)
    c.read_string(s)
    return dict(c["main"])


def write_env(d):
    path = Path(tempfile.mkdtemp()) / ".env"
    path.touch()
    for k, v in d.items():
        dotenv.set_key(path, k, v)
    text = path.read_bytes()
    shutil.rmtree(path.parent)
    return text


def read_env(b):
    return dict(dotenv.dotenv_values(stream=io.StringIO(b.decode()), interpolate=False))


def cache_args(make, set_, get, delete):
    box = {}
    return "cache/basic-cache", {
        "reset": lambda: box.update(c=make()), "set": lambda k, v, s: set_(box["c"], k, v, s) and None,
        "get": lambda k: get(box["c"], k), "delete": lambda k: delete(box["c"], k) and None,
        "advance": lambda s: clock.__setitem__(0, clock[0] + s)}


def tlru():
    return cachetools.TLRUCache(1000, ttu=lambda k, v, now: now + v[1], timer=lambda: clock[0])


def node(name):
    command = ["node", str(HERE / "node" / "cache.mjs"), name]
    return "cache/basic-cache", {n: {"session": command, "call": n} for n in ("reset", "set", "get", "delete", "advance")}


def outage(wrap, errors):
    s = {}

    def reset():
        s.update(state=[], down=False, calls=0)

    def send():
        s["calls"] += 1
        if s["down"]:
            raise ConnectionError("down")
        s["state"].append("sent")

    return "failures/dependency-outage", {
        "reset": reset, "action": wrap(send), "break_it": lambda: s.update(down=True), "mend": lambda: s.update(down=False),
        "state": lambda: s["state"], "attempts": lambda: s["calls"], "errors": errors, "limit": 3}


CASES = {
    "json (Python)": [trip(json.dumps, json.loads, JSON), calm(json.loads, ["ValueError"]), parses(json.dumps, "json", OBJECTS)],
    "orjson": [trip(orjson.dumps, orjson.loads, JSON), calm(orjson.loads, ["ValueError"]),
               parses(lambda d: orjson.dumps(d).decode(), "json", OBJECTS)],
    "ujson": [trip(ujson.dumps, ujson.loads, JSON), calm(ujson.loads, ["ValueError"]), parses(ujson.dumps, "json", OBJECTS)],
    "simplejson": [trip(simplejson.dumps, simplejson.loads, JSON), calm(simplejson.loads, ["ValueError"])],
    "msgpack": [trip(msgpack.packb, msgpack.unpackb, JSON)],
    "PyYAML": [trip(yaml.safe_dump, yaml.safe_load, JSON), calm(yaml.safe_load, ["YAMLError"])],
    "plistlib (Python)": [trip(plistlib.dumps, plistlib.loads, RECORDS)],
    "tomli-w + tomllib": [trip(tomli_w.dumps, tomllib.loads, RECORDS), parses(tomli_w.dumps, "toml", RECORDS)],
    "tomlkit": [trip(tomlkit.dumps, lambda s: tomlkit.parse(s).unwrap(), RECORDS), parses(tomlkit.dumps, "toml", RECORDS),
                calm(tomlkit.parse, ["ParseError"])],
    "xmltodict": [parses(lambda d: xmltodict.unparse({"r": d}), "xml", RECORDS)],
    "csv (Python)": [trip(write_csv, lambda s: dict(csv.reader(io.StringIO(s, newline=""))), RECORDS)],
    "configparser (Python)": [trip(write_ini, read_ini, RECORDS)],
    "python-dotenv": [trip(write_env, read_env, RECORDS)],
    "html (Python)": [trip(html.escape, html.unescape, TEXT)],
    "urllib quote (Python)": [trip(urllib.parse.quote, urllib.parse.unquote, TEXT)],
    "shlex (Python)": [trip(lambda s: shlex.quote(s), lambda s: shlex.split(s)[0], TEXT), calm(shlex.split, ["ValueError"])],
    "base64 (Python)": [trip(lambda s: base64.b64encode(s.encode()), lambda b: base64.b64decode(b).decode(), TEXT)],
    "cachetools": [cache_args(tlru, lambda c, k, v, s: c.__setitem__(k, (v, s)),
                              lambda c, k: (c.get(k) or (None,))[0], lambda c, k: c.pop(k, None))],
    "cachelib": [cache_args(lambda: cachelib.SimpleCache(threshold=10_000), lambda c, k, v, s: c.set(k, v, timeout=s),
                            lambda c, k: c.get(k), lambda c, k: c.delete(k))],
    "diskcache": [cache_args(lambda: diskcache.Cache(tempfile.mkdtemp(prefix="sc-disk-")),
                             lambda c, k, v, s: c.set(k, v, expire=s), lambda c, k: c.get(k), lambda c, k: c.delete(k))],
    "node-cache (npm)": [node("node-cache")],
    "lru-cache (npm)": [node("lru-cache")],
    "memory-cache (npm)": [node("memory-cache")],
    "tenacity": [outage(tenacity.retry(stop=tenacity.stop_after_attempt(3), reraise=True), ["ConnectionError"]),
                 outage(tenacity.retry(stop=tenacity.stop_after_attempt(3)), ["ConnectionError"])],
    "backoff": [outage(backoff.on_exception(backoff.constant, ConnectionError, max_tries=3, interval=0), ["ConnectionError"])],
}

if __name__ == "__main__":
    os.chdir(os.environ.get("NODE_LIBS", "."))
    time.time = lambda: clock[0]  # one fake clock for the caches that read the system time
    cachelib.simple.time = time.time  # it keeps its own copy of the clock
    catalog, rows = load_catalog(), []
    for library, claims in CASES.items():
        for intent, args in claims:
            result, parts = run_intent(catalog[intent], args, catalog)
            rows.append((library, intent, result.verdict, result.cases, result.detail))
            print(f"{result.verdict:13} {library:24} {intent:28} {result.cases:5}  {result.detail[:230]}")
    print(len(CASES), "libraries,", len(rows), "claims:",
          {v: sum(r[2] == v for r in rows) for v in ("passed", "failed", "could not run")})
    sys.exit(0)
