"""The score: how alike two tools read, from 0 to 1.

Each tool becomes a bag of words: its name, its description, its parameter
names and what those parameters say. Names count three times. The score is the
cosine between two bags. The weights and the two cut-offs were chosen on the
development half of the benchmark and frozen before the test half was scored.
"""
import math
import re
from collections import Counter

HIGH, LOOK = 0.60, 0.40
NAME_WEIGHT = 3

STOP = frozenset(
    "a an the of to for and or in on by with from is are be this that it its as at your you user given "
    "specified based using use which if can will not any all".split()
)


def words(text):
    """Lower-case words with camelCase split and common endings removed."""
    return [stem for stem, _ in _split(text)]


def _split(text):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text or "")
    out = []
    for w in re.findall(r"[^\W\d_]+|\d+", text):
        w = full = w.lower()
        if w in STOP:
            continue
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        else:
            w = re.sub(r"(?<=[a-z]{3})(es|s|ing|ed)$", "", w)
        out.append((w, full))
    return out


def bag(tool):
    b = Counter()
    for w in words(tool["name"]):
        b[w] += NAME_WEIGHT
    b.update(words(tool["description"]))
    for name, about in tool["params"].items():
        for w in words(name):
            b[w] += NAME_WEIGHT
        b.update(words(about))
    return b


def cosine(a, b):
    dot = sum(n * b[w] for w, n in a.items() if w in b)
    size = math.sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))
    return dot / size if size else 0.0


def score(a, b):
    return cosine(bag(a), bag(b))


def level(s):
    return "high" if s >= HIGH else "look" if s >= LOOK else "clear"


def _spelled(tools):
    """A readable form for each shortened word: the shortest one the tools use."""
    out = {}
    for t in tools:
        for text in (t["name"], t["description"], *t["params"], *t["params"].values()):
            for stem, full in _split(text):
                if stem not in out or (len(full), full) < (len(out[stem]), out[stem]):
                    out[stem] = full
    return out


def _top(counter, spelled, n=5):
    return [spelled[w] for w, _ in sorted(counter.items(), key=lambda x: (-x[1], x[0]))
            if len(spelled[w]) > 1 and not w.isdigit()][:n]


def pairs(tools):
    """Every pair of tools, most alike first, with what they share and what sets each apart."""
    bags = [bag(t) for t in tools]
    spelled = _spelled(tools)
    out = []
    for i in range(len(tools)):
        for j in range(i + 1, len(tools)):
            a, b, x, y = tools[i], tools[j], bags[i], bags[j]
            s = cosine(x, y)
            out.append({
                "a": a["name"], "b": b["name"], "score": round(s, 4), "level": level(s),
                "shared": _top(Counter({w: x[w] * y[w] for w in x if w in y}), spelled),
                "only_a": _top(Counter({w: x[w] for w in x if w not in y}), spelled),
                "only_b": _top(Counter({w: y[w] for w in y if w not in x}), spelled),
                "same_params": sorted(set(a["params"]) & set(b["params"])),
                "advice": advice(a, b),
            })
    return sorted(out, key=lambda p: (-p["score"], p["a"], p["b"]))


def advice(a, b):
    """Plain facts about the pair that a person can act on."""
    tips = []
    if a["name"] == b["name"]:
        tips.append("both have the same name, so the AI cannot say which one it means")
    for t in (a, b):
        n = len(words(t["description"]))
        if n == 0:
            tips.append(f"{t['name']} has no description")
        elif n < 4:
            tips.append(f"{t['name']} has a very short description")
    if a["description"].strip() and a["description"].strip().lower() == b["description"].strip().lower():
        tips.append("both have the same description")
    if a["params"] and set(a["params"]) == set(b["params"]):
        tips.append("both take the same parameters")
    names = [(x, y) for x, y in ((a, b), (b, a)) if x["name"].lower() not in y["description"].lower()]
    if len(names) == 2:
        tips.append("neither description says when to use the other one instead")
    return tips


def closest(request, tools):
    """The tool whose words fit a request best, or None when nothing fits."""
    q = Counter(words(request))
    best = sorted(((cosine(q, bag(t)), -i) for i, t in enumerate(tools)), reverse=True)
    return tools[-best[0][1]]["name"] if best and best[0][0] > 0 else None
