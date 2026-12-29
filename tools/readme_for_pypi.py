"""Prints the README with full addresses. PyPI shows it without the rest of the repository, so short links break there.

The release workflow uses it just before it builds the package.
"""
import re
import sys
from pathlib import Path

REPO = "yaitsmesj/claim-check"


def full(text: str, ref: str) -> str:
    def address(match):
        picture = match[1].startswith("!")
        base = f"https://raw.githubusercontent.com/{REPO}/{ref}" if picture else f"https://github.com/{REPO}/blob/{ref}"
        return f"{match[1]}({base}/{match[2]})"

    return re.sub(r"(!?\[[^\]]*\])\((?!https?://|#)([^)]+)\)", address, text)


if __name__ == "__main__":
    ref = sys.argv[1] if len(sys.argv) > 1 else "main"
    print(full((Path(__file__).parent.parent / "README.md").read_text("utf-8"), ref), end="")
