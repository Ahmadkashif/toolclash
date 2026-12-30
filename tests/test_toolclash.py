import json
import re

import pytest

from toolclash import clash, cli, read


def t(name, description="", **params):
    return {"name": name, "description": description, "params": params}


SHOP = [
    t("search_orders", "Find a customer's orders by date or status", customer_id="the customer", status="order status"),
    t("search_invoices", "Find a customer's invoices by date or status", customer_id="the customer", status="invoice status"),
    t("reset_password", "Send a password reset email", email="address of the account"),
]


def write(tmp_path, data, name="tools.json"):
    p = tmp_path / name
    p.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return str(p)


def raw(x):
    return {"name": x["name"], "description": x["description"],
            "parameters": {"type": "object", "properties": {k: {"description": v} for k, v in x["params"].items()}}}


def test_twins_rank_above_strangers():
    found = clash.pairs(SHOP)
    assert {found[0]["a"], found[0]["b"]} == {"search_orders", "search_invoices"}
    assert found[0]["level"] != "clear"
    assert all(p["level"] == "clear" for p in found[1:])


def test_score_is_symmetric_and_bounded():
    for a in SHOP:
        assert clash.score(a, a) == pytest.approx(1)
        for b in SHOP:
            assert clash.score(a, b) == pytest.approx(clash.score(b, a))
            assert 0 <= clash.score(a, b) <= 1 + 1e-9


def test_clearer_wording_lowers_the_score():
    vague = [t("get_data", "Gets data", id="id"), t("fetch_data", "Fetches data", id="id")]
    clear = [t("weather_now", "Current temperature and wind", city="place name"), t("stock_price", "Latest share price", ticker="symbol")]
    assert clash.score(*vague) >= clash.HIGH
    assert clash.score(*clear) < clash.LOOK


def test_tools_without_words_do_not_crash_or_match():
    assert clash.score(t("???"), t("!!!")) == 0
    found = clash.pairs([t("a"), t("a")])
    assert any("same name" in tip for tip in found[0]["advice"])
    assert clash.pairs([]) == [] and clash.pairs([t("one")]) == []


def test_not_only_english():
    a = t("погода", "Показывает прогноз погоды в городе", город="название")
    b = t("прогноз", "Показывает прогноз погоды на неделю", город="название")
    assert clash.score(a, b) > clash.LOOK


def test_reads_openai_anthropic_and_mcp():
    schema = {"type": "object", "properties": {"city": {"type": "string", "description": "place"}}}
    want = [{"name": "w", "description": "weather", "params": {"city": "place"}}]
    openai = [{"type": "function", "function": {"name": "w", "description": "weather", "parameters": schema}}]
    anthropic = [{"name": "w", "description": "weather", "input_schema": schema}]
    mcp = {"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "w", "description": "weather", "inputSchema": schema}]}}
    assert read.tools(openai) == read.tools(anthropic) == read.tools(mcp) == want


@pytest.mark.parametrize("bad", ["{", "3", '{"x": 1}', "[1]", '[{"description": "no name"}]', "null"])
def test_bad_lists_exit_2(tmp_path, capsys, bad):
    assert cli.main(["check", write(tmp_path, bad)]) == 2
    assert "toolclash:" in capsys.readouterr().err


def test_odd_fields_are_tolerated():
    got = read.tools([{"name": "x", "description": None, "parameters": {"properties": {"a": True, "b": {"description": 5}}}}, {"name": "y", "parameters": None}])
    assert got[0]["params"] == {"a": "", "b": "5"} and got[1]["params"] == {}


def test_exit_code_follows_the_chosen_level(tmp_path):
    twins = write(tmp_path, [raw(t("get_user", "Get a user", id="user id")), raw(t("get_users", "Get users", id="user id"))])
    apart = write(tmp_path, [raw(SHOP[0]), raw(SHOP[2])], "apart.json")
    assert cli.main(["check", twins]) == 1
    assert cli.main(["check", twins, "--fail-at", "never"]) == 0
    assert cli.main(["check", apart, "--fail-at", "look"]) == 0


def test_requests_that_fit_another_tool_are_listed(tmp_path, capsys):
    asks = "\n".join(json.dumps(r) for r in (
        {"request": "send me a password reset email", "tool": "reset_password"},
        {"request": "find invoices by date", "tool": "search_orders"}))
    f = write(tmp_path, [raw(x) for x in SHOP])
    cli.main(["check", f, "--requests", write(tmp_path, asks, "r.jsonl"), "--json"])
    tried = json.loads(capsys.readouterr().out)["requests"]
    assert [r["ok"] for r in tried] == [True, False]
    assert tried[1]["closest"] == "search_invoices"
    wrong = write(tmp_path, '{"request": "x", "tool": "nope"}', "w.jsonl")
    assert cli.main(["check", f, "--requests", wrong]) == 2


def test_demo_page_is_self_contained_and_matches_the_data(tmp_path, capsys):
    out = tmp_path / "p" / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    assert not re.search(r'(?:src|href)=|url\(|https?://', page)
    asks = [json.loads(l) for l in (cli.EXAMPLE / "shop-requests.jsonl").read_text(encoding="utf-8").splitlines()]
    wrong = sum(n for r in asks for k, n in r["picks"].items() if k and k != r["tool"])
    assert f"took a wrong tool {wrong} times" in page


def test_tool_names_are_escaped_on_the_page():
    from toolclash import page
    tools = [t("<script>alert(1)</script>", "x y"), t("b", "x y")]
    assert "<script>" not in page.build(tools, clash.pairs(tools))
