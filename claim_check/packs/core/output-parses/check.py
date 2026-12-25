import json
import tomllib
import xml.etree.ElementTree

from claim_check.targets import short


def _no_constant(name):
    raise ValueError(f"{name} is not part of JSON")


PARSERS = {
    "json": lambda text: json.loads(text, parse_constant=_no_constant),
    "toml": tomllib.loads,
    "xml": xml.etree.ElementTree.fromstring,
}


def check(ctx, target, inputs, format):
    for value in inputs:
        ctx.case()
        result = target.call(value)
        if not result.ok:
            ctx.fail(f"input {short(value)} ended with {result.describe()}")
        if not isinstance(result.value, str):
            ctx.fail(f"input {short(value)} gave {short(result.value)}, which is not text")
        try:
            PARSERS[format](result.value)
        except (ValueError, SyntaxError, RecursionError) as e:
            ctx.fail(f"input {short(value)} gave {short(result.value)}, which is not {format}: {e}")
