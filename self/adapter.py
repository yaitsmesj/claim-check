"""Points claim-check at its own code."""
import json
import re
import tomllib

from claim_check import report
from claim_check.catalog import load_catalog
from claim_check.claims import parse
from claim_check.core import PASSED, Result
from claim_check.start import _toml, template
from claim_check.suggest import suggest

CATALOG = load_catalog()


def read_claims(text):
    parse(text, CATALOG)


def result_with(verdict):
    return Result(verdict).verdict


def write_toml(value):
    return f"x = {_toml(value)}\n"


def read_toml(text):
    return tomllib.loads(text)["x"]


def start(what):
    return template(what, CATALOG)


def report_json(text):
    row = {"intent": text, "version": 1, "status": text, "pack": text, "about": text, "sentence": text, "parts": [],
           **Result(PASSED, text, 1, [text]).to_dict()}
    whole = {"request": text, "claims": [row], "no_check": [text], "left_to_you": [text]}
    report.as_text(whole), report.as_markdown(whole)
    return json.dumps(whole)


def suggested(ids, request):
    return [i.id for i, _ in suggest(request, {n: CATALOG[n] for n in ids})]


def should_suggest(intent_id, request):
    """Written in another way than suggest.py: looks for the words side by side in a list of words."""
    have = re.sub(r"[^a-z0-9_]", " ", request.lower()).split()
    for trigger in CATALOG[intent_id].suggest_when:
        want = trigger.split()
        if any(have[i:i + len(want)] == want for i in range(len(have))):
            return True
    return False
