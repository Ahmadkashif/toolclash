"""Turn the benchmark and the recorded picks into two files, dev and test.

Groups are lists that share any tool, so no tool is in both halves.
"""
import collections, hashlib, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def lines(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def flat(name):
    return re.sub(r"\W", "_", name)


def picked(text, names):
    """The first listed tool that the reply calls, or None."""
    text = text if isinstance(text, str) else json.dumps(text)
    text = text.split("</think>")[-1]
    best = None
    for n in names:
        pat = r"(?<![\w.])" + "[._ /:-]".join(map(re.escape, re.split(r"[^A-Za-z0-9]", n))) + r"(?=\s*[\(\"',:\\\]])"
        m = re.search(pat, text)
        if m and (best is None or (m.start(), -len(n)) < best[0]):
            best = ((m.start(), -len(n)), n)
    return best and best[1]


def load():
    rows = {}
    for part in ("multiple", "live_multiple"):
        key = {r["id"]: r["ground_truth"] for r in lines(DATA / f"bfcl_ans_{part}.json")}
        for r in lines(DATA / f"bfcl_{part}.json"):
            if r["id"] not in key:
                continue
            right = sorted({n for g in key[r["id"]] for n in g})
            rows[r["id"]] = {"id": r["id"], "request": " ".join(m["content"] for m in r["question"][0] if m["role"] == "user"),
                             "tools": r["function"], "right": right, "picks": {}}
    for p in (DATA / "want.txt").read_text().split():
        model = p.split("/")[2]
        for r in lines(DATA / "res" / p):
            if r["id"] in rows:
                rows[r["id"]]["picks"][model] = picked(r["result"], [t["name"] for t in rows[r["id"]]["tools"]])
    return list(rows.values())


def split(rows):
    boss = {}

    def find(x):
        while boss.setdefault(x, x) != x:
            x = boss[x]
        return x

    for r in rows:
        first = find(r["tools"][0]["name"])
        for t in r["tools"][1:]:
            boss[find(t["name"])] = first
            first = find(first)
    groups = collections.defaultdict(list)
    for r in rows:
        groups[find(r["tools"][0]["name"])].append(r)
    out = {"dev": [], "test": []}
    for g in groups.values():
        name = min(t["name"] for r in g for t in r["tools"])
        out["test" if int(hashlib.sha256(name.encode()).hexdigest(), 16) % 2 else "dev"] += g
    return out, groups


if __name__ == "__main__":
    rows = load()
    parts, groups = split(rows)
    print(len(rows), "requests,", len(groups), "groups, biggest", sorted(map(len, groups.values()))[-5:])
    for k, v in parts.items():
        (DATA / f"{k}.json").write_text(json.dumps(v))
        print(k, len(v))
