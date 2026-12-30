"""Cut the demo's list and its recorded picks from the development half, and the scores for its chart."""
import collections, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "toolclash" / "example"
NAMES = {"get_product_details", "inventory_management", "order_status_check", "product_search"}
rows = [r for r in json.loads((ROOT / "data" / "dev.json").read_text()) if {t["name"] for t in r["tools"]} == NAMES]
# the wording of the tools changed over time, so keep only the commonest version
text = lambda r: json.dumps(r["tools"], sort_keys=True)
common = collections.Counter(map(text, rows)).most_common(1)[0][0]
print(len(rows), "requests before keeping one version of the list")
rows = [r for r in rows if text(r) == common]
print(len(rows), "after")
(OUT / "shop-tools.json").write_text(json.dumps(rows[0]["tools"], indent=1, ensure_ascii=False) + "\n")
with open(OUT / "shop-requests.jsonl", "w") as f:
    for r in rows:
        picks = collections.Counter(p or "" for p in r["picks"].values())
        f.write(json.dumps({"request": r["request"], "tool": r["right"][0], "picks": dict(picks.most_common())}, ensure_ascii=False) + "\n")
s = json.loads((ROOT / "study" / "test.json").read_text())
(OUT / "scores.json").write_text(json.dumps({k: s[k] for k in ("requests", "models", "picks", "pairs", "bands")}, indent=1) + "\n")
