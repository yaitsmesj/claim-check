import base64
import json
import urllib.parse

from claim_check.steps import stop_if_broken
from claim_check.targets import SessionTarget, short

MARKER = "canary/7f3a+secret@example"
PLACE = "SECRET"


def put(value):
    """Replace SECRET with the marker, also inside lists and tables."""
    if isinstance(value, str):
        return value.replace(PLACE, MARKER)
    if isinstance(value, list):
        return [put(v) for v in value]
    if isinstance(value, dict):
        return {put(k): put(v) for k, v in value.items()}
    return value


FORMS = {"as it is": MARKER, "as base64": base64.b64encode(MARKER.encode()).decode().rstrip("="),
         "percent-encoded": urllib.parse.quote(MARKER, safe=""), "inside JSON": json.dumps(MARKER)[1:-1]}


def check(ctx, target, inputs):
    if isinstance(target, SessionTarget):
        ctx.cannot_run("what a session logs is not seen, so use a Python function or { command = [...], json = true }")
    if PLACE not in repr(inputs):
        ctx.cannot_run("no input contains the text SECRET")
    results = []
    for value in inputs:
        ctx.case()
        result = target.call(put(value))
        results.append(result)
        places = {"output": repr(result.value), "error message": result.message, "printed or logged text": result.printed}
        for place, text in places.items():
            for form, secret in FORMS.items():
                if secret in text:
                    ctx.fail(f"input {short(value)}: the secret is in the {place}, {form}")
    stop_if_broken(ctx, results)
