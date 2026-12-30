"""Draws the pictures in the docs. Every terminal picture shows what a command really printed just now.

Usage: python tools/make_images.py
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
WIDTH, LINE, CHAR = 96, 21, 8.43
COLOURS = [(r"\[PASS\]|\[ ok \]|\[noticed\]", "#4ade80"), (r"\[FAIL\]|\[MISSED \]", "#fb7185"), (r"\[\?\?\?\?\]", "#fbbf24"),
           (r"^\s*->.*", "#fda4af"), (r"^\$.*", "#93c5fd"), (r"^(Nobody checked|These need a person).*", "#fcd34d"),
           (r"^\s*#.*|^\s*//.*", "#94a3b8"), (r"^\+ .*", "#4ade80"), (r"^- .*(?=;$)|^- .*;", "#fb7185")]


def spans(line):
    """Colour the first pattern that fits."""
    for pattern, colour in COLOURS:
        m = re.search(pattern, line)
        if m:
            a, b, c = (html.escape(x) for x in (line[:m.start()], m[0], line[m.end():]))
            return f'{a}<tspan fill="{colour}">{b}</tspan>{c}'
    return html.escape(line)


def terminal(name, title, text, alt, moving=False):
    lines = []
    for line in text.rstrip("\n").split("\n"):
        indent = " " * (len(line) - len(line.lstrip()))
        lines += textwrap.wrap(line, WIDTH, subsequent_indent=indent, drop_whitespace=True, replace_whitespace=False,
                               break_long_words=True) or [""]
    width, height = int(WIDTH * CHAR + 44), len(lines) * LINE + 66
    style = "text{font:14px ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace;white-space:pre}"
    if moving:
        style += ("@media (prefers-reduced-motion:no-preference){.l{animation:in .25s both}"
                  "@keyframes in{from{opacity:0}to{opacity:1}}}")
    body = []
    for number, line in enumerate(lines):
        delay = f' class="l" style="animation-delay:{0.6 + number * 0.12:.2f}s"' if moving and number else ""
        body.append(f'<text x="22" y="{number * LINE + 62}" fill="#e2e8f0" xml:space="preserve"{delay}>{spans(line)}</text>')
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{html.escape(alt)}"><style>{style}</style>'
        f'<rect width="100%" height="100%" rx="10" fill="#0f172a"/><path d="M0 34H{width}" stroke="#334155"/>'
        f'<text x="22" y="22" fill="#94a3b8">{html.escape(title)}</text>' + "\n".join(body) + "</svg>\n", "utf-8")


def run(*command, cwd=ROOT):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    done = subprocess.run([sys.executable, "-m", "claim_check", *command], cwd=cwd, env=env, capture_output=True, text=True)
    return f"$ claim-check {' '.join(command)}\n\n{done.stdout or done.stderr}"


def shorter(text, *drop):
    """Leaves out lines, never changes one. The docs say that this was done."""
    return "\n".join(x for x in text.split("\n") if not any(re.search(d, x) for d in drop))


DETAILS = (r"looked at ", r"^       `", r"^       After .*`", r"^       For .*`")


def payments():
    text = run("run", "examples/node-payments/claims.toml")
    terminal("payments-fail", "The check finds the mistake", shorter(text, *DETAILS),
             "The report. Charges and refunds always add up: failed. After a refund of 300 from 500, a refund of 201 was "
             "accepted.", moving=True)
    wrong = "    if (amount > (this.paid.get(order) ?? 0)) throw new RangeError(\"more than was paid\");"
    fixed = [("    if (amount > (this.paid.get(order) ?? 0)) throw", "    if (amount > (this.paid.get(order) ?? 0) - "
              "(this.back.get(order) ?? 0)) throw"),
             ("    const id = this.provider.refund(order, amount);\n", "    const id = this.provider.refund(order, amount);\n"
              "    this.back.set(order, (this.back.get(order) ?? 0) + amount);\n"),
             ("this.done = new Map(); }", "this.done = new Map(); this.back = new Map(); }")]
    code = (ROOT / "examples/node-payments/shop.js").read_text("utf-8")
    assert wrong in code
    part = code[code.index("  refund("):code.rindex("}")]
    terminal("payments-code", "shop.js", part.replace(wrong, "    // Can you see the mistake?\n" + wrong),
             "The refund function. It compares each refund with the full payment.")
    for old, new in fixed:
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "examples" / "node-payments"
        shutil.copytree(ROOT / "examples/node-payments", copy)
        (copy / "shop.js").write_text(code, "utf-8")
        text = run("run", "examples/node-payments/claims.toml", cwd=folder)
    assert "1 passed, 0 failed" in text
    terminal("payments-pass", "The same command after the fix", shorter(text, *DETAILS),
             "The same report after the fix. Everything passed, and the gaps are still listed.")


def reviews():
    """A change to three files in a new repository, with two review notes in the commit message."""
    when = {"GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}  # the same picture each time

    def git(*command):
        subprocess.run(["git", "-c", "user.name=ann", "-c", "user.email=ann@example.com", *command], cwd=folder, check=True,
                       capture_output=True, env={**os.environ, **when})

    with tempfile.TemporaryDirectory() as folder:
        git("init", "-b", "main")
        git("commit", "--allow-empty", "-m", "Start")
        git("checkout", "-b", "change")
        for name in ("src/login.py", "src/prices.py", "src/search.py"):
            file = Path(folder) / name
            file.parent.mkdir(exist_ok=True)
            file.write_text("x = 1\n", "utf-8")
        git("add", ".")
        git("commit", "-m", "Add login and prices\n\n"
            "Review-Note: family=anthropic; saw=src/login.py,src/prices.py; verdict=approve\n"
            "Review-Note: family=openai; saw=src/prices.py; verdict=changes")
        text = run("reviews", "--base", "main", cwd=folder)
    terminal("reviews-gaps", "Two AI models reviewed this change. What did they miss?", text,
             "The report. The review breadth is 0 of 5. 2 independent reviewers. The login file is high risk and only one model "
             "family saw it. Nobody saw the "
             "search file. One reviewer asks for changes.")


def two_parts():
    parts = [(20, "Claim checks", "Does it do what I asked?", ["The request becomes small claims.", "A program tests each one, no AI."],
              "#dbeafe"),
             (410, "Multi-model review", "Who looked at it?", ["Which AI models and people", "reviewed which files."], "#ede9fe")]
    s = []
    for x, head, question, lines, fill in parts:
        s.append(f'<rect x="{x}" y="20" width="370" height="128" rx="10" fill="{fill}" stroke="#475569"/>'
                 f'<text x="{x + 185}" y="50" class="h">{head}</text><text x="{x + 185}" y="76" class="q">{question}</text>' +
                 "".join(f'<text x="{x + 185}" y="{104 + 20 * i}">{t}</text>' for i, t in enumerate(lines)) +
                 f'<path d="M{x + 185} 150v22" stroke="#475569" stroke-width="2" marker-end="url(#a)"/>')
    s.append('<rect x="20" y="178" width="760" height="66" rx="10" fill="#fef3c7" stroke="#475569"/>'
             '<text x="400" y="206" class="h">What nobody checked, and what nobody reviewed</text>'
             '<text x="400" y="230">so you know where to look yourself</text>')
    (OUT / "two-parts.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 264" width="800" height="264" role="img" aria-label="'
        'Two parts. Claim checks: does it do what I asked? Multi-model review: who looked at it? Both show what nobody checked or '
        'reviewed."><style>text{font:15px system-ui,sans-serif;text-anchor:middle;fill:#1e293b}.h{font-weight:600;'
        'font-size:18px}.q{font-style:italic}</style><defs><marker id="a" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" '
        'markerHeight="5" orient="auto"><path d="M0 0l8 4-8 4z" fill="#475569"/></marker></defs>'
        '<rect width="800" height="264" rx="12" fill="#ffffff"/>' + "".join(s) + "</svg>\n", "utf-8")


def shop():
    text = run("run", "projects/shop/claims.toml")
    assert "23 passed" in text
    terminal("shop-pass", "23 claims about one small shop", "\n".join(
        x for x in text.split("\n") if not x.startswith("       ")), "All 23 claims about the shop passed. 7 things have no "
        "check and 3 are left to a person.")
    done = subprocess.run([sys.executable, "projects/shop/plant_bugs.py"], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout
    terminal("shop-bugs", "Now break it, 29 times", "$ python projects/shop/plant_bugs.py\n\n" + done.stdout,
             "A list of 29 mistakes. 26 were noticed and 3 were missed.")


def own_intent():
    with tempfile.TemporaryDirectory() as folder:
        pack = Path(folder) / "my-pack"
        shutil.copytree(ROOT / "examples/own-pack/claim_check_web_text", pack)
        for file in (pack / "pack.toml", pack / "slug-plain-characters" / "intent.toml"):
            file.write_text(file.read_text("utf-8").replace('"web-text', '"my-pack'), "utf-8")
        file = pack / "slug-plain-characters" / "intent.toml"
        good = file.read_text("utf-8")
        file.write_text(re.sub(r'sentence = ".*"', 'sentence = "For each input in {inputs}, {target} returns a proper slug."',
                               good), "utf-8")
        first = run("--pack", "my-pack", "gate", "my-pack", cwd=folder)
        file.write_text(good, "utf-8")
        second = run("--pack", "my-pack", "gate", "my-pack", cwd=folder)
    terminal("own-intent", "First with the word 'proper', then with a defined meaning", first + "\n" + second,
             "The gate refuses the word proper, and accepts the sentence after it says what a slug may contain.")


def diagram():
    boxes = [(20, "You ask", ["“Add a login”"], "#dbeafe"), (218, "Small claims", ["exact sentences,", "every word defined"], "#dbeafe"),
             (416, "Your adapter", ["says which function", "is which"], "#dbeafe"), (614, "Checks", ["ordinary code,", "no AI"], "#dcfce7")]
    ends = [(20, "passed or failed", "with an example of the mistake", "#dcfce7"), (284, "no check yet", "an open issue for someone", "#fef3c7"),
            (548, "left to you", "looks, wording, choices", "#fce7f3")]
    s = []
    for x, head, lines, fill in boxes:
        s.append(f'<rect x="{x}" y="20" width="166" height="92" rx="10" fill="{fill}" stroke="#475569"/>'
                 f'<text x="{x + 83}" y="50" class="h">{head}</text>' +
                 "".join(f'<text x="{x + 83}" y="{74 + 19 * i}">{t}</text>' for i, t in enumerate(lines)))
        if x < 600:
            s.append(f'<path d="M{x + 168} 66h26" stroke="#475569" stroke-width="2" marker-end="url(#a)"/>')
    s.append('<path d="M697 114v26H400v20" fill="none" stroke="#475569" stroke-width="2" marker-end="url(#a)"/>'
             '<text x="400" y="184" class="h">One report</text>')
    for x, head, line, fill in ends:
        s.append(f'<rect x="{x}" y="200" width="232" height="70" rx="10" fill="{fill}" stroke="#475569"/>'
                 f'<text x="{x + 116}" y="230" class="h">{head}</text><text x="{x + 116}" y="253">{line}</text>')
    (OUT / "how-it-works.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 290" width="800" height="290" role="img" aria-label="'
        'A request becomes small claims. An adapter connects them to your code. Checks without AI give one report with three '
        'parts: passed or failed, no check yet, and left to you."><style>text{font:14px system-ui,sans-serif;'
        'text-anchor:middle;fill:#1e293b}.h{font-weight:600;font-size:16px}</style><defs><marker id="a" viewBox="0 0 8 8" '
        'refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0l8 4-8 4z" fill="#475569"/></marker>'
        '</defs><rect width="800" height="290" rx="12" fill="#ffffff"/>' + "".join(s) + "</svg>\n", "utf-8")


if __name__ == "__main__":
    for draw in (payments, reviews, two_parts, shop, own_intent, diagram):
        draw()
