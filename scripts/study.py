"""Do flagged pairs really cause more wrong picks? Usage: study.py dev|test"""
import collections, json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from toolclash import clash, read  # noqa: E402

part = sys.argv[1]
rows = json.loads((ROOT / "data" / f"{part}.json").read_text())
models = sorted(rows[0]["picks"])


def auc(s, y):
    pos = [a for a, b in zip(s, y) if b]
    neg = [a for a, b in zip(s, y) if not b]
    return sum((p > n) + .5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def overlap(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0


METHODS = {
    "toolclash": clash.score,
    "name and description": lambda a, b: clash.cosine(collections.Counter(clash.words(a["name"] + " " + a["description"])),
                                                     collections.Counter(clash.words(b["name"] + " " + b["description"]))),
    "description words": lambda a, b: overlap(clash.words(a["description"]), clash.words(b["description"])),
    "name words": lambda a, b: clash.cosine(collections.Counter(clash.words(a["name"])), collections.Counter(clash.words(b["name"]))),
    "parameter names": lambda a, b: overlap(clash.words(" ".join(a["params"])), clash.words(" ".join(b["params"]))),
}

# a pair of tools: chances = picks where one was right and the other was on offer
P = {}
calls = wrong = none = 0
wrong_by_model = collections.Counter()
for r in rows:
    raw = {t["name"]: read.tool(t) for t in r["tools"]}
    for m, p in r["picks"].items():
        calls += 1
        none += p is None
        bad = p is not None and p not in r["right"]
        wrong += bad
        wrong_by_model[m] += bad
    for g in r["right"]:
        if g not in raw:
            continue
        for t in raw:
            if t in r["right"]:
                continue
            key = tuple(sorted(json.dumps(raw[x], sort_keys=True, ensure_ascii=False) for x in (g, t)))
            e = P.setdefault(key, {"chances": 0, "mixed": 0, "models": set(), "lists": set()})
            e["chances"] += len(models)
            who = [m for m, p in r["picks"].items() if p == t]
            e["mixed"] += len(who)
            e["models"].update(who)
            e["lists"].add(min(raw))

items = []
for (a, b), e in P.items():
    a, b = json.loads(a), json.loads(b)
    items.append({"a": a["name"], "b": b["name"], **{k: f(a, b) for k, f in METHODS.items()}, "chances": e["chances"],
                  "mixed": e["mixed"], "models": len(e["models"]), "list": min(e["lists"])})
y = [i["mixed"] / i["chances"] >= .02 for i in items]
rate = lambda s: sum(i["mixed"] for i in s) / max(1, sum(i["chances"] for i in s))
out = {"part": part, "requests": len(rows), "models": len(models), "picks": calls, "wrong_tool": wrong, "no_tool": none,
       "pairs": len(items), "pairs_mixed_up": sum(y), "wrong_by_model": dict(wrong_by_model.most_common()), "methods": {}, "bands": []}

n_flag = sum(i["toolclash"] >= clash.LOOK for i in items)
for name in METHODS:
    top = sorted(items, key=lambda i: -i[name])
    flagged = top[:n_flag] if name != "toolclash" else [i for i in items if i[name] >= clash.LOOK]
    out["methods"][name] = {"auc": round(auc([i[name] for i in items], y), 3), "flagged": len(flagged),
                            "mixed_up_pairs_found": sum(i["mixed"] / i["chances"] >= .02 for i in flagged),
                            "wrong_picks_inside": sum(i["mixed"] for i in flagged), "wrong_picks_all": sum(i["mixed"] for i in items),
                            "rate_flagged": round(rate(flagged), 5), "rate_rest": round(rate([i for i in items if i not in flagged]), 5)}
for lo, hi in ((0, .2), (.2, .4), (.4, .6), (.6, 1.01)):
    s = [i for i in items if lo <= i["toolclash"] < hi]
    out["bands"].append({"from": lo, "to": min(hi, 1), "pairs": len(s), "chances": sum(i["chances"] for i in s),
                         "mixed": sum(i["mixed"] for i in s), "rate": round(rate(s), 5)})

# chance range: resample whole groups of lists that share tools
groups = collections.defaultdict(list)
for i, t in zip(items, y):
    groups[i["a"].split("_")[0].split(".")[0]].append((i, t))
rng = random.Random(1)
gs = list(groups.values())
diff = {k: [] for k in METHODS if k != "toolclash"}
own = []
for _ in range(1000):
    s = [x for _ in gs for x in rng.choice(gs)]
    yy = [t for _, t in s]
    if not any(yy) or all(yy):
        continue
    base = auc([i["toolclash"] for i, _ in s], yy)
    own.append(base)
    for k in diff:
        diff[k].append(base - auc([i[k] for i, _ in s], yy))
ci = lambda v: [round(sorted(v)[int(len(v) * q)], 3) for q in (.025, .975)]
out["auc_range"] = ci(own)
out["auc_lead_range"] = {k: ci(v) for k, v in diff.items()}

# does matching words against the request point at the same trouble?
z = {True: [0, 0, 0], False: [0, 0, 0]}
for r in rows:
    ts = [read.tool(t) for t in r["tools"]]
    miss = clash.closest(r["request"], ts) not in r["right"]
    z[miss][0] += 1
    z[miss][1] += sum(p is not None and p not in r["right"] for p in r["picks"].values())
    z[miss][2] += len(models)
out["requests_words_miss"] = {"requests": z[True][0], "ai_wrong": round(z[True][1] / z[True][2], 5)}
out["requests_words_hit"] = {"requests": z[False][0], "ai_wrong": round(z[False][1] / z[False][2], 5)}
out["worst"] = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in i.items() if k not in ("list",)}
                for i in sorted(items, key=lambda i: -i["mixed"] / i["chances"])[:12]]
(ROOT / "study").mkdir(exist_ok=True)
(ROOT / "study" / f"{part}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in out.items() if k not in ("worst", "wrong_by_model")}, indent=1))
