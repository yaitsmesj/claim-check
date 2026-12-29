"""Test 4: do reviewers from two model families miss different problems? See PROTOCOL.md.

python score_reviewers.py PATH_TO/code-review-benchmark/offline [OUT.json]
"""
import glob, json, random, sys
from itertools import combinations

root = sys.argv[1]
FAMILY = {"claude": "anthropic", "claude-code": "anthropic", "mra-claude": "anthropic", "mra-openai": "openai", "gemini": "google", "gemini-v2": "google"}
CORE = {"bug", "security", "concurrency", "data", "api", "perf", "test_gap", "doc_defect"}
TOOLS = [*FAMILY, "mra-mix"]
judges = {f.split("/")[-2]: json.load(open(f)) for f in sorted(glob.glob(root + "/results/*/evaluations.json"))}
data = json.load(open(root + "/results/benchmark_data.json"))


def table(use, categories=CORE):
    """pull request -> list of problems -> tool -> found"""
    out = {}
    for pr, entry in data.items():
        rows = []
        for g in entry["golden_comments"]:
            if g["category"] not in categories:
                continue
            row = {}
            for t in TOOLS:
                votes = [any(x["golden_comment"] == g["comment"] for x in judges[j][pr][t]["true_positives"]) for j in use if t in judges[j].get(pr, {})]
                row[t] = bool(votes) and 2 * sum(votes) >= len(votes)
            rows.append(row)
        out[pr] = rows
    return out


def numbers(rows):
    n = len(rows)
    miss = {t: sum(not r[t] for r in rows) / n for t in TOOLS}
    lift = {(a, b): sum(not r[a] and not r[b] for r in rows) / n / (miss[a] * miss[b]) for a, b in combinations(FAMILY, 2)}
    raw = {p: lift[p] * miss[p[0]] * miss[p[1]] for p in lift}
    mean = lambda d, same: (lambda v: sum(v) / len(v))([x for (a, b), x in d.items() if (FAMILY[a] == FAMILY[b]) == same])
    return {"miss": miss, "lift": lift, "raw": raw, "within": mean(lift, True), "across": mean(lift, False), "ratio": mean(lift, False) / mean(lift, True), "raw_within": mean(raw, True), "raw_across": mean(raw, False)}


def report(use, categories=CORE, rounds=10000):
    t = table(use, categories)
    prs = list(t)
    got = numbers([r for p in prs for r in t[p]])
    rng = random.Random(20261229)
    ratios = []
    for _ in range(rounds):
        try:
            ratios.append(numbers([r for p in rng.choices(prs, k=len(prs)) for r in t[p]])["ratio"])
        except ZeroDivisionError:
            pass
    ratios.sort()
    got["range"] = [ratios[int(len(ratios) * q)] for q in (0.025, 0.975)] if ratios else None
    rows = [r for p in prs for r in t[p]]
    got["n"] = len(rows)
    single = lambda *ts: sum(any(r[x] for x in ts) for r in rows)
    got["found"] = {x: single(x) for x in TOOLS}
    got["together"] = {"mra-claude + mra-openai": single("mra-claude", "mra-openai"), "claude + claude-code": single("claude", "claude-code")}
    got["extra"] = {x: sum(len(judges[j][p][x]["false_positives"]) for j in use for p in prs if x in judges[j].get(p, {})) / len(use) for x in TOOLS}
    return got


if __name__ == "__main__":
    out = {"all judges": report(list(judges))}
    for j in judges:
        out["judge " + j] = report([j], rounds=1000)
    out["strict group"] = report(list(judges), CORE - {"perf", "test_gap", "doc_defect"}, 2000)
    for k, v in out.items():
        print(f"{k}: n={v['n']} within={v['within']:.2f} across={v['across']:.2f} ratio={v['ratio']:.2f} range={v['range'][0]:.2f}-{v['range'][1]:.2f}")
    v = out["all judges"]
    print("found", v["found"], "\ntogether", v["together"], "\nextra comments", {k: round(x) for k, x in v["extra"].items()})
    print({" + ".join(k): (round(x, 2), round(v["raw"][k] * v["n"])) for k, x in v["lift"].items()})
    if len(sys.argv) > 2:
        for v in out.values():
            v["lift"] = {" + ".join(k): x for k, x in v["lift"].items()}
            v["raw"] = {" + ".join(k): x for k, x in v["raw"].items()}
        json.dump(out, open(sys.argv[2], "w"), indent=1)
