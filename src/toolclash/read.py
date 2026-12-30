"""Read tool lists in the shapes that agents use."""
import json


class BadList(ValueError):
    pass


def tool(raw):
    if not isinstance(raw, dict):
        raise BadList("each tool must be an object")
    f = raw["function"] if isinstance(raw.get("function"), dict) else raw
    if not isinstance(f.get("name"), str) or not f["name"].strip():
        raise BadList("a tool has no name")
    schema = next((f[k] for k in ("parameters", "input_schema", "inputSchema") if isinstance(f.get(k), dict)), {})
    props = schema.get("properties")
    props = props if isinstance(props, dict) else {}
    return {
        "name": f["name"],
        "description": f["description"] if isinstance(f.get("description"), str) else "",
        "params": {k: str(v.get("description") or "") if isinstance(v, dict) else "" for k, v in props.items()},
    }


def tools(data):
    """OpenAI, Anthropic or MCP tools, as a list or under "tools"."""
    for _ in range(2):
        if isinstance(data, dict):
            data = data.get("tools", data.get("result"))
    if not isinstance(data, list):
        raise BadList('expected a list of tools, or an object with "tools"')
    return [tool(t) for t in data]


def load(text):
    try:
        return tools(json.loads(text))
    except json.JSONDecodeError as e:
        raise BadList(f"not valid JSON: {e}") from None


def load_requests(text):
    """One JSON object per line: {"request": "...", "tool": "the right one"}."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip():
            try:
                r = json.loads(line)
                out.append((str(r["request"]), str(r["tool"])))
            except (json.JSONDecodeError, KeyError, TypeError):
                raise BadList(f'line {n} needs "request" and "tool"') from None
    return out
