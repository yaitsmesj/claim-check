"""Runs one claim and writes the result to a file. Started by the runner, not by people."""
import json
import sys
from pathlib import Path

from claim_check import targets
from claim_check.runner import PRINTED, open_claims, run_intent


def main() -> None:
    path, number, out = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    targets.OUTPUT = out.with_name(PRINTED)
    file, catalog = open_claims(path)
    claim = file.claims[number]
    result, parts = run_intent(catalog[claim.intent], claim.args, catalog)
    data = {**result.to_dict(), "parts": [{"intent": n, **r.to_dict()} for n, r in parts]}
    out.write_text(json.dumps(data, ensure_ascii=True), "utf-8")


if __name__ == "__main__":
    main()
