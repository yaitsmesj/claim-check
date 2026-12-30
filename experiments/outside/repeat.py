"""Repeat the outside tests. Python 3.11+, git and the internet; test 2 also needs Java, test 3 needs uv.

    python experiments/outside/repeat.py ai-code      # test 1, about 2 minutes
    python experiments/outside/repeat.py new-check    # the check core/listed-results on new tasks, about 2 minutes
    python experiments/outside/repeat.py languages    # test 2, about 3 minutes
    python experiments/outside/repeat.py old-bugs     # test 3, about 5 minutes
    python experiments/outside/repeat.py reviewers    # test 4, seconds after a download of 110 MB

It downloads the public data, checks that it is the data we used, and runs the claims that were written blind. The code it runs was
written by AI models and strangers, so use a machine or container that you can throw away. Options: --work FOLDER, --draw (test 1
and new-check: judge all published answers again and draw again, about 5 minutes).
"""
import argparse, gzip, hashlib, io, json, os, random, re, shutil, subprocess, sys, urllib.request, venv, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clean import clean

HERE = Path(__file__).resolve().parent
SEED = 20261229
SAMPLES = ["chatgpt_temp_0.0", "chatgpt_temp_0.8", "codegen-16b_temp_0.0", "gpt-4_temp_0.0", "gptneo-2b_temp_0.0", "incoder-6b_temp_0.0", "mistral-7b_temp_0.0",
           "polycoder_temp_0.0", "santacoder_temp_0.0", "stablelm-7b_temp_0.0", "starcoder_temp_0.0", "vicuna-13b_temp_0.0"]
SAMPLES_MBPP = ["code-llama-7b", "codegen-16b", "codegen-6b", "codet5p-16b", "codet5p-2b", "codet5p-6b", "deepseek-coder-1.3b-instruct",
                "deepseek-coder-6.7b-instruct", "gpt-3.5-turbo", "gpt-4-1106-preview", "mistral-7b", "starcoder", "wizardcoder-15b"]
# Inputs that a file can't hold, or a rule of its own instead of "equal"
SPECIAL_MBPP = {2, 7, 63, 64, 70, 75, 94, 106, 111, 116, 120, 124, 132, 140, 222, 232, 237, 250, 252, 259, 261, 272, 273, 278, 299, 394, 405, 409,
                413, 421, 424, 429, 445, 446, 470, 473, 558, 560, 579, 580, 581, 596, 614, 615, 616, 630, 720, 722, 726, 737, 740, 744, 750, 753, 763,
                769, 780, 787, 791, 794, 808, 809}
QUIXBUGS = "4257f44b0ff1181dedaedee6a447e133219fcebf"
sha = lambda text: hashlib.sha256(text.encode()).hexdigest()[:16]


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def unpack(name, folder):
    for path, text in json.loads((HERE / name).read_text()).items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text)


def clean_python(work, *packages):
    """claim-check in an environment of its own, because up to 0.2.0 the programs that it starts see its packages too."""
    folder = work / ("claim-check-env" + "-".join(["", *[x.split("=")[0] for x in packages]]))
    if not folder.exists():
        venv.create(folder, with_pip=True)
        subprocess.run([folder / "bin/pip", "-q", "install", HERE.parent.parent, *packages], check=True)
    return str(folder / "bin/python")


def clone(folder, url, commit):
    """One commit. The folder gets its name only when everything is there."""
    if not folder.exists():
        part = folder.with_name(folder.name + ".part")
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir(parents=True)
        for args in (["init", "-q"], ["fetch", "-q", "--depth", "1", url, commit], ["checkout", "-q", "FETCH_HEAD"]):
            subprocess.run(["git", "-C", part, *args], check=True)
        part.rename(folder)
    return folder


def published(work):
    """HumanEval+ and the answers that its authors published: {task: problem}, {"model/n": {task: code}}"""
    lines = gzip.decompress(get("https://github.com/evalplus/humanevalplus_release/releases/download/v0.1.10/HumanEvalPlus.jsonl.gz")).decode().splitlines()
    problems = {p["task_id"].replace("/", "_"): p for p in map(json.loads, lines)}
    answers = {}
    for model in SAMPLES:
        z = zipfile.ZipFile(io.BytesIO(get(f"https://github.com/evalplus/evalplus/releases/download/v0.1.0/{model}.zip")))
        for name in z.namelist():
            m = re.search(r"(HumanEval_\d+)/(\d+)\.py$", name)
            if m and int(m[2]) < 20:
                answers.setdefault(f"{model}/{m[2]}", {})[m[1]] = z.read(name).decode(errors="replace").replace("# CANNOT PARSE", "").strip()
    return problems, answers


def published_mbpp():
    """The same for MBPP+, without the tasks that evalplus treats in a special way. Answers are cleaned like evalplus does it."""
    lines = gzip.decompress(get("https://github.com/evalplus/mbppplus_release/releases/download/v0.2.0/MbppPlus.jsonl.gz")).decode().splitlines()
    problems = {p["task_id"].replace("/", "_"): p for p in map(json.loads, lines)}
    problems = {t: p for t, p in problems.items() if int(t.split("_")[1]) not in SPECIAL_MBPP}
    answers = {}
    for model in SAMPLES_MBPP:
        z = zipfile.ZipFile(io.BytesIO(get(f"https://github.com/evalplus/evalplus/releases/download/v0.2.0/{model}_temp_0.0.zip")))
        for name in z.namelist():
            m = re.search(r"(Mbpp_\d+)/0\.py$", name)
            if m and m[1] in problems:
                code = clean(z.read(name).decode(errors="replace"), problems[m[1]]["entry_point"])
                if code:
                    answers.setdefault(model, {})[m[1]] = code
    return problems, answers


def judge(problem, source):
    """right, looks done or fails: by HumanEval+ only"""
    both = lambda x: json.loads(x) if isinstance(x, str) else list(x)  # one task of MBPP+ has {} for "no more inputs"
    job = {"ep": problem["entry_point"], "ref": problem["prompt"] + problem["canonical_solution"], "cand": source, "base": both(problem["base_input"]), "plus": both(problem["plus_input"]), "atol": float(problem["atol"] or 0)}
    try:
        r = subprocess.run([sys.executable, "-I", HERE / "ground_truth.py"], input=json.dumps(job), capture_output=True, text=True, timeout=25)
        bad = json.loads(r.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        return "fails"
    return "fails" if bad["base"] != [] else "right" if bad["plus"] == [] else "looks done"


def ai_code(work, draw_again):
    score(work, draw_again, *published(work), "results/ai_code_draw.json", "blind.json")
    show_ai_code(json.loads((work / "ai_code.json").read_text()))
    review = json.loads((HERE / "results/ai_code_review.json").read_text())
    said = lambda code, v: sum(r["code"] == code and r["verdict"] == v for r in review)
    print(f"plain AI review (recorded, not repeated): caught {said('wrong', 'wrong')} of {len(review) // 2}; flagged {said('right', 'wrong')} right answers")


def new_check(work, draw_again):
    score(work, draw_again, *published_mbpp(), "results/listed_results_draw.json", "blind-listed-results.json", count=40)
    show_ai_code(json.loads((work / "ai_code.json").read_text()))


def score(work, draw_again, problems, answers, draw, blind, count=None):
    drawn = json.loads((HERE / draw).read_text())
    official = lambda t: problems[t]["prompt"] + problems[t]["canonical_solution"]
    number = lambda t: int(t.split("_")[1])
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        if draw_again:
            groups = {}
            for who, byt in answers.items():
                for t, code in byt.items():
                    groups.setdefault((t, code), who)
            verdicts = dict(zip(groups, pool.map(lambda k: judge(problems[k[0]], k[1]), groups)))
            pick = random.Random(SEED + 1 if count else SEED)
            of = lambda t, v: sorted(code for (task, code), x in verdicts.items() if task == t and x == v)
            tasks = [t for t in sorted(problems, key=number) if of(t, "looks done") and of(t, "right")]
            if count:
                tasks = [t for t in tasks if judge(problems[t], official(t)) == "right"]
                tasks = sorted(pick.sample(tasks, min(count, len(tasks))), key=number)
            again = {t: [sha(pick.choice(of(t, v))) for v in ("looks done", "right")] for t in tasks}
            print("same draw as ours:", again == {t: [d["wrong"]["sha"], d["right"]["sha"]] for t, d in drawn.items()})
        jobs, full = [], {}
        for t, d in drawn.items():
            code = {k: answers[d[k]["who"]][t] for k in ("wrong", "right")}
            assert all(sha(code[k]) == d[k]["sha"] for k in code), f"{t}: the published answer changed"
            full[t] = {"official": official(t), **{k: {"src": v} for k, v in code.items()}, "all_wrong": [], "all_right": []}
            jobs += [(t, k, v) for k, v in code.items()] + [(t, "official", official(t))]
        for (t, k, _), v in zip(jobs, pool.map(lambda j: judge(problems[j[0]], j[2]), jobs)):
            assert v == ("looks done" if k == "wrong" else "right"), f"{t}: the bigger tests say {v} for {k}"
    print(f"the bigger tests agree: {len(drawn)} wrong and {2 * len(drawn)} right answers")
    shutil.rmtree(work / "blind", ignore_errors=True)
    unpack(blind, work / "blind")
    (work / "draw.json").write_text(json.dumps(full))
    subprocess.run([sys.executable, HERE / "score_ai_code.py", work / "draw.json", work / "blind", clean_python(work, "pytest"), work / "ai_code.json"], check=True)


def show_ai_code(results):
    tasks = sorted({r["task"] for r in results})
    at = {(r["way"], r["task"], r["kind"]): r for r in results if r["n"] == 0 and not r["kind"].startswith("all_")}
    for way in ("claims", "tests"):
        bad = lambda t, kind: {c[0] if way == "tests" else i for i, c in enumerate(at[way, t, kind].get("claims", [])) if at[way, t, kind]["verdict"] == "failed" and (way == "tests" or c[1] == "failed")}
        caught = [t for t in tasks if bad(t, "wrong") - bad(t, "official")]
        flagged = lambda kind: sum(at[way, t, kind]["verdict"] == "failed" for t in tasks)
        print(f"{way}: caught {len(caught)} of {len(tasks)} wrong answers; flagged {flagged('right')} of {len(tasks)} right AI answers and {flagged('official')} official ones; "
              f"nothing fits: {sum(at[way, t, 'wrong']['verdict'] == 'nothing fits' for t in tasks)}")


def languages(work):
    quix = clone(work / "QuixBugs", "https://github.com/jkoppel/QuixBugs", QUIXBUGS)
    names = json.loads((HERE / "results/quixbugs_draw.json").read_text())
    classes = work / "classes"
    classes.mkdir(exist_ok=True)
    sources = [quix / k / f"{n.upper()}.java" for n in names for k in ("java_programs", "correct_java_programs")]
    subprocess.run(["javac", "-nowarn", "-d", classes, "-sourcepath", quix, HERE / "Bridge.java", *sources], check=True, stderr=subprocess.DEVNULL)
    unpack("blind.json", work / "blind")
    out = work / "languages.json"
    subprocess.run([sys.executable, HERE / "score_languages.py", HERE / "results/quixbugs_draw.json", work / "blind", quix, classes, clean_python(work, "pytest"), out], check=True)
    at = {(r["name"], r["language"], r["kind"]): r for r in json.loads(out.read_text())}
    for l in ("python", "java"):
        caught = [n for n in names if any(a[1] == "failed" and b[1] == "passed" for a, b in zip(at[n, l, "wrong"].get("claims", []), at[n, l, "right"].get("claims", [])))]
        print(f"{l}: caught {len(caught)} of {len(names)}; flagged on the right program: {[n for n in names if at[n, l, 'right']['verdict'] == 'failed']}")


def old_bugs(work):
    unpack("bugsinpy.json", work / "bugsinpy")
    home = work / "bugsinpy"
    data = clone(work / "BugsInPy", "https://github.com/soarsmu/BugsInPy", BUGSINPY)
    python = clean_python(work, "colorama==0.4.6", "decorator==5.3.2", "psutil==7.2.2", "pyyaml==6.0.5", "six==1.17.0")
    urls = {"black": "psf/black", "httpie": "jakubroztocil/httpie", "luigi": "spotify/luigi", "scrapy": "scrapy/scrapy", "thefuck": "nvbn/thefuck", "tornado": "tornadoweb/tornado", "youtube-dl": "ytdl-org/youtube-dl"}
    for env in ("black2", "httpie", "luigi", "scrapy", "thefuck", "tornado", "ytdl"):
        if not (home / f"py38-{env}").exists():
            subprocess.run(["uv", "venv", "-q", "--python", "3.8", home / f"py38-{env}"], check=True)
            if (home / f"environments/{env}.txt").exists():
                subprocess.run(["uv", "pip", "install", "-q", "--python", home / f"py38-{env}/bin/python", "-r", home / f"environments/{env}.txt"], check=True)
    for f in (home / "claims").rglob("*"):  # the claims name the folders of the computer where they were written
        if f.is_file():
            f.write_text(f.read_text().replace("/home/claude/bench/scripts/server.py", f"{home}/server.py").replace("/home/claude/bench/py38-", f"{home}/py38-").replace("/home/claude/blind/", f"{home}/claims/"))

    def one(folder):
        project, number = folder.name.rsplit("-", 1)
        info = (data / f"projects/{project}/bugs/{number}/bug.info").read_text()
        found = {}
        for kind in ("buggy", "fixed"):
            commit = re.search(rf"{kind}_commit_id\W+(\w+)", info)[1]
            code = clone(home / "code" / folder.name / kind, f"https://github.com/{urls[project]}", commit)
            if project == "black":
                (code / "_black_version.py").write_text('version = "0"\n')
            r = subprocess.run([python, "-m", "claim_check", "run", "claims.toml", "--format", "json"], cwd=folder, env={**os.environ, "CC_SRC": str(code), "PYTHONIOENCODING": "utf-8"}, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            found[kind] = [c["verdict"] for c in json.loads(r.stdout)["claims"]]
        return folder.name, any(a == "failed" and b == "passed" for a, b in zip(found["buggy"], found["fixed"])), "failed" in found["fixed"], found

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(one, sorted((home / "claims").iterdir())))
    for name, caught, flagged, found in rows:
        print(f"{name:15} {'caught' if caught else 'missed':7} {'flagged after the fix' if flagged else ''}")
        if "could not run" in found["buggy"] + found["fixed"]:
            print("   no answer for a claim: check the setup")
    print(f"caught {sum(r[1] for r in rows)} of {len(rows)}; flagged after the fix {sum(r[2] for r in rows)}; caught and quiet after the fix {sum(r[1] and not r[2] for r in rows)}")


def reviewers(work):
    data = clone(work / "code-review-benchmark", "https://github.com/withmartian/code-review-benchmark", REVIEWS)
    subprocess.run([sys.executable, HERE / "score_reviewers.py", data / "offline"], check=True)


BUGSINPY = "11c5f1eea954a42132cfd06bf257766a7963e0fd"
REVIEWS = "2fe7cc4fb993801774b1d39ab7066be6105692b7"
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("test", choices=["ai-code", "new-check", "languages", "old-bugs", "reviewers"])
    p.add_argument("--work", type=Path, default=Path("outside-tests"))
    p.add_argument("--draw", action="store_true")
    a = p.parse_args()
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    {"ai-code": lambda: ai_code(work, a.draw), "new-check": lambda: new_check(work, a.draw), "languages": lambda: languages(work), "old-bugs": lambda: old_bugs(work), "reviewers": lambda: reviewers(work)}[a.test]()
