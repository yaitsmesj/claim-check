"""Test 1: run the blind claims and the blind ordinary tests on published AI code. See PROTOCOL.md.

python score_ai_code.py DRAW.json BLIND_FOLDER CLAIM_CHECK_PYTHON OUT.json
"""
import json, os, resource, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

draw, blind, python, out = sys.argv[1:]
draw = json.load(open(draw))


def limit():
    """Some of this code never ends or fills the memory."""
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))


def claims(task, source):
    """caught: at least one claim failed. nothing: no claims were written."""
    folder = f"{blind}/claims/{task}"
    if not os.path.exists(folder + "/claims.toml"):
        return {"verdict": "nothing fits"}
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(folder, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        Path(t, "subject.py").write_text(source)
        try:
            r = subprocess.run([python, "-m", "claim_check", "run", "claims.toml", "--format", "json"], cwd=t, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL, preexec_fn=limit)
            found = [(c["intent"], c["verdict"], c["detail"][:200]) for c in json.loads(r.stdout)["claims"]]
        except Exception as error:
            return {"verdict": "could not run", "claims": [str(error)[:200]]}
    verdicts = {v for _, v, _ in found}
    return {"verdict": "failed" if "failed" in verdicts else "could not run" if "could not run" in verdicts else "passed", "claims": found}


def tests(task, source):
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(f"{blind}/tests/{task}/test_subject.py", t)
        Path(t, "subject.py").write_text(source)
        try:
            r = subprocess.run([python, "-m", "pytest", "-q", "--tb=no", "-rfE", "-p", "no:cacheprovider", "test_subject.py"], cwd=t, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL, preexec_fn=limit)
        except subprocess.TimeoutExpired:
            return {"verdict": "could not run", "claims": [["no answer in time"]]}
        return {"verdict": {0: "passed", 1: "failed"}.get(r.returncode, "failed" if "Error" in r.stdout else "could not run"), "claims": [[l.split(" - ")[0]] for l in r.stdout.splitlines() if l.startswith(("FAILED", "ERROR"))]}


jobs = []
for task, d in draw.items():
    items = [("official", 0, d["official"])] + [(k, 0, d[k]["src"]) for k in ("wrong", "right")]
    items += [("all_" + k, i, x["src"]) for k in ("wrong", "right") for i, x in enumerate(d["all_" + k])]
    jobs += [(way, task, kind, i, source) for kind, i, source in items for way in ("claims", "tests")]
print(len(jobs), "runs", flush=True)
with ThreadPoolExecutor(6) as pool:
    results = list(pool.map(lambda j: {"way": j[0], "task": j[1], "kind": j[2], "n": j[3], **{"claims": claims, "tests": tests}[j[0]](j[1], j[4])}, jobs))
json.dump(results, open(out, "w"), indent=0)
