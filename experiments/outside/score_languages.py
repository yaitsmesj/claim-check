"""Test 2: the same blind claims on the Python and the Java version of QuixBugs. See PROTOCOL.md.

python score_languages.py NAMES.json BLIND_FOLDER QUIXBUGS_FOLDER JAVA_CLASSES CLAIM_CHECK_PYTHON OUT.json
"""
import json, os, re, resource, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

names, blind, quix, classes, python, out = sys.argv[1:]
env = {k: v for k, v in os.environ.items() if k != "JAVA_TOOL_OPTIONS"}
PYTHON_SIDE = '''import sys, types
sys.path.insert(0, {quix!r})
from {package}.{name} import {name} as real


def {name}(*args):
    answer = real(*args)
    answer = list(answer) if isinstance(answer, types.GeneratorType) else answer
    return [list(x) if isinstance(x, tuple) else x for x in answer] if isinstance(answer, list) else answer
'''
JAVA_SIDE = '''import atexit, json, subprocess
java = subprocess.Popen({command!r}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
atexit.register(java.kill)


def {name}(*args):
    java.stdin.write(json.dumps({{"call": {name!r}, "args": args}}) + "\\n")
    java.stdin.flush()
    answer = json.loads(java.stdout.readline())
    if "error" in answer:
        raise type(answer["error"], (Exception,), {{}})(answer["message"])
    return answer["value"]
'''


def run(job):
    name, language, kind = job
    folder = f"{blind}/claims/quix_{name}"
    if not os.path.exists(folder + "/claims.toml"):
        return {"name": name, "language": language, "kind": kind, "verdict": "nothing fits"}
    package = ("correct_" if kind == "right" else "") + f"{language}_programs"
    command = ["java", "-Xmx256m", "-Xss512k", "-cp", classes, "Bridge", package]
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(folder, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        side = PYTHON_SIDE if language == "python" else JAVA_SIDE
        Path(t, "subject.py").write_text(side.format(quix=quix, package=package, name=name, command=command))
        if language == "java":  # claims that call the code directly use claim-check's own way to other languages
            text = Path(t, "claims.toml").read_text()
            direct = "{ session = " + json.dumps(command) + f', call = "{name}" }}'
            Path(t, "claims.toml").write_text(re.sub(rf'"python:subject:{name}"', lambda _: direct, text))
        limit = (lambda: resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))) if language == "python" else None
        try:
            r = subprocess.run([python, "-m", "claim_check", "run", "claims.toml", "--format", "json"], cwd=t, env=env, capture_output=True, text=True, timeout=400, stdin=subprocess.DEVNULL, preexec_fn=limit)
            found = [(c["intent"], c["verdict"], c["detail"][:200]) for c in json.loads(r.stdout)["claims"]]
        except Exception as error:
            return {"name": name, "language": language, "kind": kind, "verdict": "could not run", "claims": [str(error)[:300]]}
    verdicts = {v for _, v, _ in found}
    return {"name": name, "language": language, "kind": kind, "verdict": "failed" if "failed" in verdicts else "could not run" if "could not run" in verdicts else "passed", "claims": found}


jobs = [(n, l, k) for n in json.load(open(names)) for l in ("python", "java") for k in ("wrong", "right")]
with ThreadPoolExecutor(4) as pool:
    results = list(pool.map(run, jobs))
json.dump(results, open(out, "w"), indent=0)
