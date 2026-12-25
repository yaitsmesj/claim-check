"""Writes docs/map.md: what people ask for, and which checks answer it. Usage: python tools/make_map.py"""
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from claim_check.catalog import load_pack  # noqa: E402

PLACES = ["projects/shop/claims.toml", "examples/node-payments/claims.toml", "examples/python-cache/claims.toml",
          "self/claims.toml"]
ORDER = ["signin", "payments", "cache", "uploads", "failures", "core"]


def make() -> str:
    used = {}
    for place in PLACES:
        for claim in tomllib.loads((ROOT / place).read_text("utf-8")).get("claim", []):
            used.setdefault(claim["intent"], {})[place] = claim["about"]
    folders = {p.parent.name: p.parent for p in (ROOT / "claim_check" / "packs").glob("*/pack.toml")}
    packs = [load_pack(folders[n]) for n in [*ORDER, *sorted(set(folders) - set(ORDER))]]
    parts = {i for p in packs for x in p.intents.values() for i in [*x.includes, x.whole] if i}
    total = sum(len(p.intents) for p in packs)
    lines = ["# The map: from what people ask to what gets checked", "",
             "Made by `python tools/make_map.py` from the packs. Don't edit it by hand.", "",
             f"{total} intents in {len(packs)} packs. **In use** links to a claims file you can copy from. "
             "A gap is a check that nobody has written yet, so it is also an invitation.", ""]
    for pack in packs:
        lines += [f"## {pack.name}", "", pack.description, "",
                  *([f"People ask for: {', '.join(pack.tasks)}", ""] if pack.tasks else []),
                  "| Intent | What it checks | In use |", "|---|---|---|"]
        for i in sorted(pack.intents.values(), key=lambda x: (not x.includes, x.id in parts, x.id)):
            where = ", ".join(f"[{Path(p).parent.name}](../{p})" for p in used.get(i.id, {}))
            made = f" **Made of:** {', '.join(x.split('/')[1] for x in [*i.includes, i.whole])}." if i.includes else ""
            name = f"`{i.id}`" + (" (part)" if i.id in parts else "")
            lines.append(f"| {name} | {i.sentence.replace('|', chr(92) + '|')}{made} | {where} |")
        if pack.no_check:
            lines += ["", "Gaps:", "", *(f"- {x}" for x in pack.no_check)]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    (ROOT / "docs" / "map.md").write_text(make(), "utf-8")
