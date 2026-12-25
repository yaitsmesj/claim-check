"""Plants small bugs in claim-check itself and counts which safety net notices.

This is how we find out how much the self-check is worth. Usage: python experiments/mutate.py [how many]
       python experiments/mutate.py shop [how many]    (plants them in projects/shop and runs its claims)
"""
import ast
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["core.py", "runner.py", "claims.py", "gate.py", "catalog.py", "report.py", "suggest.py", "inputs.py", "targets.py"]
NETS = {
    "self-check": [sys.executable, "-m", "claim_check", "run", "self/claims.toml", "--timeout", "20"],
    "library gate": [sys.executable, "-m", "claim_check", "gate"],
    "plain tests": [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-f"],
}
SHOP_NET = {"claims of the shop": [sys.executable, "-m", "claim_check", "run", "projects/shop/claims.toml", "--timeout", "20"]}
SWAP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.And: ast.Or, ast.Or: ast.And,
        ast.Add: ast.Sub, ast.Sub: ast.Add}


def places(tree):
    """Every spot where one small change makes a different program."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
            yield node, "compare"
        elif isinstance(node, ast.BoolOp):
            yield node, "and/or"
        elif isinstance(node, ast.If):
            yield node, "if never"
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            yield node, "not removed"
        elif isinstance(node, ast.Constant) and type(node.value) in (bool, int):
            yield node, "constant"
        elif isinstance(node, ast.Return) and node.value is not None:
            yield node, "return none"


def change(node, kind):
    if kind == "compare":
        node.ops[0] = SWAP[type(node.ops[0])]()
    elif kind == "and/or":
        node.op = SWAP[type(node.op)]()
    elif kind == "if never":
        node.test = ast.Constant(False)
    elif kind == "not removed":
        node.op = ast.UAdd()
        node.operand = ast.Call(ast.Name("bool", ast.Load()), [node.operand], [])
    elif kind == "constant":
        node.value = (not node.value) if isinstance(node.value, bool) else node.value + 1
    else:
        node.value = ast.Constant(None)


def noticed(folder, command) -> bool:
    env = {**os.environ, "PYTHONPATH": str(folder), "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        return subprocess.run(command, cwd=folder, env=env, capture_output=True, timeout=45).returncode != 0
    except subprocess.TimeoutExpired:
        return True


def try_one(job, nets=None):
    name, index = job
    tree = ast.parse((ROOT / "claim_check" / name).read_text("utf-8"))
    node, kind = list(places(tree))[index]
    line = node.lineno
    change(node, kind)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp) / "copy"
        shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", "__pycache__", "experiments"))
        (folder / "claim_check" / name).write_text(ast.unparse(ast.fix_missing_locations(tree)), "utf-8")
        return name, line, kind, {net: noticed(folder, command) for net, command in (nets or NETS).items()}


def shop(how_many):
    files = sorted(p.name for p in (ROOT / "projects/shop/shop").glob("*.py"))
    jobs = [(f"../projects/shop/shop/{f}", i) for f in files
            for i, _ in enumerate(places(ast.parse((ROOT / "projects/shop/shop" / f).read_text("utf-8"))))]
    chosen = random.Random(1).sample(jobs, min(how_many, len(jobs)))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(lambda job: try_one(job, SHOP_NET), chosen))
    print(f"shop: {sum(any(r[3].values()) for r in rows)} of {len(rows)} planted bugs noticed ({len(jobs)} places in all)")
    for name, line, kind, seen in rows:
        if not any(seen.values()):
            print(f"  not noticed: {name.split('/')[-1]}:{line} ({kind})")


if __name__ == "__main__":
    if sys.argv[1:2] == ["shop"]:
        shop(int(sys.argv[2]) if len(sys.argv) > 2 else 60)
        sys.exit()
    for net, command in NETS.items():
        if noticed(ROOT, command):
            sys.exit(f"{net} already fails without a planted bug")
    jobs = [(f, i) for f in FILES
            for i, _ in enumerate(places(ast.parse((ROOT / "claim_check" / f).read_text("utf-8"))))]
    total = len(jobs)
    core = [j for j in jobs if j[0] == "core.py"]
    rest = random.Random(1).sample([j for j in jobs if j[0] != "core.py"], int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        rows = list(pool.map(try_one, core + rest))
    for title, part in (("core.py, every place", rows[:len(core)]), ("other files, random sample", rows[len(core):])):
        print(f"\n{title}: {len(part)} planted bugs")
        for net in NETS:
            print(f"  noticed by {net}: {sum(r[3][net] for r in part)}")
        print(f"  noticed by at least one: {sum(any(r[3].values()) for r in part)}")
        for name, line, kind, seen in part:
            if not any(seen.values()):
                print(f"  not noticed: {name}:{line} ({kind})")
    print(f"\n{total} places in all")
