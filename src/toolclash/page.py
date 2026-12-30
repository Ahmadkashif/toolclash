"""The demo page: one real tool list drawn as a patch bay."""
import collections
import html
import json
from pathlib import Path

EXAMPLE = Path(__file__).parent / "example"
E = html.escape
COLOUR = {"high": "#c8321f", "look": "#d08a00", "clear": "#b9c0b4"}

CSS = """
:root{--ink:#1d2a24;--soft:#5d6b62;--paper:#eef1e8;--card:#fbfcf7;--line:#cfd6c8;--red:#c8321f;--amber:#d08a00}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 ui-sans-serif,system-ui,sans-serif}
main{max-width:920px;margin:0 auto;padding:28px 18px 48px}
h1{font:700 clamp(27px,5vw,42px)/1.1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:-.03em;margin:0 0 10px;max-width:22ch}
h2{font:700 19px/1.3 ui-monospace,Menlo,Consolas,monospace;margin:38px 0 6px}
p{margin:0 0 12px;max-width:66ch}.soft{color:var(--soft)}small{color:var(--soft)}
.bay{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 6px 4px;margin:16px 0}
svg{display:block;width:100%;max-width:560px;height:auto;margin:0 auto}.pairs{display:grid;gap:10px}@media(min-width:760px){.pairs{grid-template-columns:1fr 1fr}}svg text{font-family:ui-monospace,Menlo,Consolas,monospace;fill:var(--ink)}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;padding:4px 12px 10px;color:var(--soft)}
.key i{display:inline-block;width:22px;height:5px;border-radius:3px;margin-right:6px;vertical-align:middle}
.pair{background:var(--card);border:1px solid var(--line);border-left:6px solid var(--c);border-radius:8px;padding:12px 14px}
.pair b{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:15px;overflow-wrap:anywhere}
.pair p{margin:6px 0 0;font-size:15px}.pair .n{float:right;font:700 20px ui-monospace,Menlo,Consolas,monospace;color:var(--c)}
.asks{list-style:none;padding:0;margin:14px 0}.asks li{border-top:1px solid var(--line);padding:12px 0}
.asks q{display:block}.bar{display:flex;height:16px;border-radius:4px;overflow:hidden;margin:8px 0 4px;background:var(--line)}
.bar span{height:100%}.asks small{overflow-wrap:anywhere}
.row{display:grid;grid-template-columns:118px 1fr 58px;gap:10px;align-items:center;margin:8px 0;font-size:15px}
.row div{background:#dde2d6;border-radius:4px;height:22px}.row div span{display:block;height:100%;border-radius:4px;min-width:3px}
.row b{font-family:ui-monospace,Menlo,Consolas,monospace;text-align:right}
@media(max-width:480px){.row{grid-template-columns:92px 1fr 54px;font-size:14px}}
"""


def arcs(tools, found, mixed):
    names = [t["name"] for t in tools]
    gap, top = 62, 34
    y = {n: top + i * gap for i, n in enumerate(names)}
    parts = []
    for p in sorted(found, key=lambda p: p["score"]):
        a, b = sorted((y[p["a"]], y[p["b"]]))
        reach = 50 + (b - a) * .62
        parts.append(f'<path d="M196 {a} C{196 + reach:.0f} {a} {196 + reach:.0f} {b} 196 {b}" fill="none" '
                     f'stroke="{COLOUR[p["level"]]}" stroke-width="{1.5 + p["score"] * 9:.1f}" stroke-linecap="round" '
                     f'opacity="{1 if p["level"] != "clear" else .7}"><title>{E(p["a"])} and {E(p["b"])}: {p["score"]:.2f}</title></path>')
    for n in names:
        parts.append(f'<circle cx="196" cy="{y[n]}" r="7" fill="#fbfcf7" stroke="#1d2a24" stroke-width="2.5"/>'
                     f'<text x="180" y="{y[n] + 4}" text-anchor="end" font-size="12.5" font-weight="600">{E(n)}</text>')
    return (f'<svg viewBox="0 0 380 {top * 2 + gap * (len(names) - 1)}" role="img" '
            f'aria-label="The four tools, joined by lines that are thicker when they read more alike">{"".join(parts)}</svg>')


def build(tools, found):
    asks = [json.loads(l) for l in (EXAMPLE / "shop-requests.jsonl").read_text(encoding="utf-8").splitlines()]
    s = json.loads((EXAMPLE / "scores.json").read_text(encoding="utf-8"))
    mixed = collections.Counter()
    for r in asks:
        for got, n in r["picks"].items():
            if got and got != r["tool"]:
                mixed[frozenset((got, r["tool"]))] += n
    total = sum(mixed.values())
    cards = ""
    for p in found:
        n = mixed[frozenset((p["a"], p["b"]))]
        cards += (f'<div class="pair" style="--c:{COLOUR[p["level"]] if p["level"] != "clear" else "#7d8a80"}"><span class="n">{p["score"]:.2f}</span>'
                  f'<b>{E(p["a"])} / {E(p["b"])}</b><p>Both say <em>{E(", ".join(p["shared"]))}</em>.</p>'
                  f'<p>AI models mixed these two up <strong>{n}</strong> {"time" if n == 1 else "times"}.</p></div>')
    rows = ""
    models = sum(asks[0]["picks"].values())
    for r in sorted(asks, key=lambda r: r["picks"].get(r["tool"], 0))[:4]:
        good = r["picks"].get(r["tool"], 0)
        none = r["picks"].get("", 0)
        wrong = models - good - none
        others = ", ".join(f"{n} took {E(t)}" for t, n in r["picks"].items() if t and t != r["tool"])
        rows += (f'<li><q>{E(r["request"])}</q><div class="bar" role="img" aria-label="{good} right, {wrong} wrong, {none} no tool">'
                 f'<span style="width:{good / models:.1%};background:#3f7d5a"></span><span style="width:{wrong / models:.1%};background:var(--red)"></span></div>'
                 f'<small>Right tool: {E(r["tool"])}, chosen by {good} of {models}. {others}{f". {none} chose no tool" if none else ""}.</small></li>')
    most = max(b["rate"] for b in s["bands"])
    names = ("under 0.2", "0.2 to 0.4", "0.4 to 0.6", "0.6 and up")
    cols = ("#8c988f", "#8c988f", "var(--amber)", "var(--red)")
    bands = "".join(f'<div class="row"><span>{n}</span><div><span style="width:{b["rate"] / most:.1%};background:{c}"></span></div><b>{b["rate"]:.2%}</b></div>'
                    for n, c, b in zip(names, cols, s["bands"]))
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>toolclash: tools an AI will mix up</title><style>{CSS}</style><main>
<h1>These tools sound alike to an AI.</h1>
<p>A shop's AI helper has four tools. It picks one by reading their descriptions. The thicker the line, the more alike two of them read.</p>
<div class="bay">{arcs(tools, found, mixed)}
<div class="key"><span><i style="background:var(--red)"></i>high, 0.6 and up</span><span><i style="background:var(--amber)"></i>worth a look, 0.4 to 0.6</span><span><i style="background:#b9c0b4"></i>ok</span></div></div>
<h2>Did real AI models mix them up?</h2>
<p>{models} model setups answered {len(asks)} requests with this list. They took a wrong tool {total} times. The score never sees those answers.</p>
<div class="pairs">{cards}</div>
<h2>The hardest requests</h2>
<p class="soft">Green took the right tool, red a wrong one, grey none.</p>
<ul class="asks">{rows}</ul>
<h2>Does it hold for other tools?</h2>
<p>On {s["requests"]} requests and {s["pairs"]} pairs of tools kept aside until the rule was fixed, this is how often a model took the wrong one of the two:</p>
{bands}
<p class="soft">Most flagged pairs are still picked correctly most of the time. A flag means "check the wording", not "this will fail".</p>
<p><small>The list, requests and picks are from the Berkeley Function Calling Leaderboard (Apache 2.0). This shop list was in the half used to choose the rule; the bars above come from the other half. toolclash compares words and uses no AI model.</small></p>
</main></html>"""
