"""Prints the README for PyPI. It is shown there without the rest of the repository, so short links need full addresses, and the
package can be installed by its name.

The release workflow uses it just before it builds the package.
"""
import re
import sys
from pathlib import Path

REPO = "yaitsmesj/claim-check"


def full(text: str, ref: str) -> str:
    def address(match):
        kind = "raw.githubusercontent.com/{}/{}" if match[1].endswith((".svg", ".png")) else "github.com/{}/blob/{}"
        return f"](https://{kind.format(REPO, ref)}/{match[1]})"

    text = re.sub(rf"(?:claimchecks @ )?https://github\.com/{REPO}/archive/refs/tags/v[\d.]+\.zip", "claimchecks", text)
    return re.sub(r"\]\((?!https?://|#)([^)]+)\)", address, text)


if __name__ == "__main__":
    ref = sys.argv[1] if len(sys.argv) > 1 else "main"
    print(full((Path(__file__).parent.parent / "README.md").read_text("utf-8"), ref), end="")
