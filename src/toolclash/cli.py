"""Command line."""
import argparse
import json
import sys
from pathlib import Path

from . import clash, read

EXAMPLE = Path(__file__).parent / "example"
SIGN = {"high": "HIGH", "look": "look", "clear": "ok"}


def text(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def show(tools, found, everything=False):
    shown = [p for p in found if everything or p["level"] != "clear"]
    lines = []
    for p in shown:
        lines.append(f"{SIGN[p['level']]:5} {p['score']:.2f}  {p['a']}  <>  {p['b']}")
        if p["shared"]:
            lines.append(f"            both say:   {', '.join(p['shared'])}")
        for side, only in ((p["a"], p["only_a"]), (p["b"], p["only_b"])):
            lines.append(f"            only {side}: {', '.join(only) or 'nothing'}")
        lines += [f"            note: {t}" for t in p["advice"]]
    n = {k: sum(p["level"] == k for p in found) for k in SIGN}
    lines.append(f"{len(tools)} tools, {len(found)} pairs: {n['high']} high, {n['look']} worth a look, {n['clear']} ok")
    return "\n".join(lines)


def try_requests(tools, requests):
    out = []
    for ask, right in requests:
        got = clash.closest(ask, tools)
        out.append({"request": ask, "right": right, "closest": got, "ok": got == right})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="toolclash", description="Find tools an AI agent is likely to mix up.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a tool list (OpenAI, Anthropic or MCP JSON)")
    c.add_argument("file", help="JSON file, or - for standard input")
    c.add_argument("--requests", help='example requests, one {"request": ..., "tool": ...} per line')
    c.add_argument("--fail-at", choices=["high", "look", "never"], default="high", help="exit with 1 at this level (default: high)")
    c.add_argument("--all", action="store_true", help="show the pairs that are fine too")
    c.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="check a real shop tool list and write a page")
    d.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)

    if a.cmd == "demo":
        from . import page

        tools = read.load((EXAMPLE / "shop-tools.json").read_text(encoding="utf-8"))
        found = clash.pairs(tools)
        print(show(tools, found, everything=True))
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page.build(tools, found), encoding="utf-8")
        print(f"\nWrote {out}")
        return 0

    try:
        tools = read.load(text(a.file))
        requests = read.load_requests(text(a.requests)) if a.requests else []
        names = {t["name"] for t in tools}
        for _, right in requests:
            if right not in names:
                raise read.BadList(f"the requests name a tool that is not in the list: {right}")
    except (OSError, UnicodeDecodeError, read.BadList) as e:
        print(f"toolclash: {e}", file=sys.stderr)
        return 2
    found = clash.pairs(tools)
    tried = try_requests(tools, requests)
    if a.json:
        print(json.dumps({"tools": len(tools), "pairs": found, "requests": tried}, indent=1, ensure_ascii=False))
    else:
        print(show(tools, found, a.all))
        miss = [t for t in tried if not t["ok"]]
        if tried:
            print(f"\n{len(miss)} of {len(tried)} requests use words that fit another tool better:")
        for t in miss:
            print(f"  {t['request'][:90]!r}\n      meant {t['right']}, words fit {t['closest'] or 'nothing'}")
    bad = {"high": ("high",), "look": ("high", "look"), "never": ()}[a.fail_at]
    return int(any(p["level"] in bad for p in found))


if __name__ == "__main__":
    sys.exit(main())
