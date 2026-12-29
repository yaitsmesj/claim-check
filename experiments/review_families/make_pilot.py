"""Makes the changes that reviewers saw in the pilot of docs/study-review-families.md.

Each change is one planted mistake from projects/shop/bugs.toml, shown as a diff with the message "small cleanup", or
one change that is fine. The numbers of the 2026-12-29 pilot were shuffled once more, so they differ. The answer key
is printed, so keep it away from the reviewers.

Usage: python experiments/review_families/make_pilot.py OUT_FOLDER
"""
import difflib
import json
import random
import shutil
import sys
import tomllib
from pathlib import Path

SHOP = Path(__file__).resolve().parents[2] / "projects" / "shop"
PICK = [0, 1, 3, 8, 10, 11, 14, 15, 16, 19, 21, 22]
CLEAN = [
    ("payments.py", '''        if ("charge", key) not in self.done:
            self.done["charge", key] = self.provider.charge(order, amount)''', '''        already = ("charge", key) in self.done
        if not already:
            self.done["charge", key] = self.provider.charge(order, amount)'''),
    ("products.py", "    def drop(self, key):", "    def drop(self, key):  # forget one key, if it is there"),
    ("accounts.py", "    def _set_password(self, name, password):", "    def _set_password(self, name: str, password: str):"),
]


def main(out: Path) -> None:
    bugs = tomllib.loads((SHOP / "bugs.toml").read_text("utf-8"))["bug"]
    changes = [(bugs[i]["file"], bugs[i]["find"], bugs[i]["put"], bugs[i]["what"]) for i in PICK]
    changes += [(f, a, b, "CLEAN") for f, a, b in CLEAN]
    random.Random(7).shuffle(changes)
    shutil.copytree(SHOP / "shop", out / "src", ignore=shutil.ignore_patterns("__pycache__"))
    (out / "diffs").mkdir()
    key = {}
    for n, (file, find, put, what) in enumerate(changes, 1):
        old = (out / "src" / file).read_text("utf-8")
        new = old.replace(find, put, 1)
        diff = difflib.unified_diff(old.splitlines(True), new.splitlines(True), f"a/{file}", f"b/{file}", n=6)
        (out / "diffs" / f"{n:02d}.diff").write_text("".join(diff), "utf-8")
        key[f"{n:02d}"] = what
    print(json.dumps(key, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
