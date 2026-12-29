"""Discover priced stable releases. Only promote validated candidates to dev."""
import ast
import base64
import json
import os
from pathlib import Path
import re
from decimal import Decimal
from urllib.request import Request, urlopen

BACKEND = Path("src/figurecheck/web/help_chat.py")
FAMILY = re.compile(r"gpt-(\d+(?:\.\d+)?)-(luna|terra|sol|astra)")
TIERS = ("Standard", "Fast")


def prices(text):
    result = {}
    tier = None
    for line in text.splitlines():
        if line.startswith("#"):
            tier = next((t for t in TIERS if line == f"### {t} pricing data"), None)
        if tier and line.startswith("| gpt-"):
            name, *cells = (s.strip() for s in line.strip("|").split("|"))
            if FAMILY.fullmatch(name) and len(cells) == 10 and all(
                    re.fullmatch(r"\$\d+(?:\.\d+)?", s) for s in cells):
                if tier in result.setdefault(name, {}):
                    raise ValueError("Ambiguous price row")
                result[name][tier] = tuple(Decimal(s[1:]) for s in cells)
    return result


def version(model):
    major, _, minor = FAMILY.fullmatch(model)[1].partition(".")
    return int(major), int(minor or 0)


def candidate(old, rates):
    if set(rates.get(old, {})) != set(TIERS):
        raise ValueError(f"Missing current pricing for {old}")
    for name in sorted(rates, key=version, reverse=True):
        if not name.endswith("-" + old.split("-")[-1]) or version(name) <= version(old):
            continue
        if all(t in rates[name] and all(a <= b for a, b in zip(rates[name][t], rates[old][t]))
               for t in TIERS):
            return name
        print(f"::warning::{name} needs manual pricing review")
    return None


def api(path, data=None):
    req = Request("https://api.openai.com/v1/" + path,
                  data=json.dumps(data).encode() if data else None,
                  headers={"Authorization": "Bearer " + os.environ["MODEL_TEST_KEY"],
                           "Content-Type": "application/json"})
    with urlopen(req, timeout=90) as response:
        return json.load(response)


def probe(name, family):
    if api("models/" + name)["id"] != name:
        raise ValueError("Unavailable model")
    # Synthetic file only. Check the edit schema and Fast on the same call.
    csv = base64.b64encode(b"Time,Mass\n1,8\n2,13\n").decode()
    effort = "high" if family == "astra" else "medium"
    body = dict(model=name, store=False, max_output_tokens=1024, reasoning={"effort": effort})
    schema = {"type": "object", "properties": {k: {"type": "string"} for k in ("x_col", "y_col")},
              "required": ["x_col", "y_col"], "additionalProperties": False}
    result = api("responses", dict(body, service_tier="fast", input=[{"role":"user","content":[
        {"type":"input_text","text":"Graph the second column against the first. Return exact header names."},
        {"type":"input_file","filename":"sample.csv","file_data":"data:text/csv;base64," + csv}]}],
        text={"format":{"type":"json_schema","name":"axes","strict":True,"schema":schema}}))
    parts = [p for item in result["output"] for p in item.get("content", []) if p["type"] == "output_text"]
    if (result["status"] != "completed" or result.get("service_tier") not in ("fast", "priority")
            or json.loads(parts[0]["text"]) != {"x_col":"Time", "y_col":"Mass"}):
        raise ValueError("Graph or Fast check failed")
    if family == "sol":
        body["reasoning"] = {"effort":"xhigh"}
    web = api("responses", dict(body, input="Find and cite the official NASA homepage in one sentence.",
              tools=[{"type":"web_search"}], tool_choice="required", max_tool_calls=1))
    if web["status"] != "completed" or not any(a.get("type") == "url_citation" for i in web["output"]
            for p in i.get("content", []) for a in p.get("annotations", [])):
        raise ValueError("Web citation check failed")


def update(old, new):
    def label(model):
        _, number, family = model.split("-")
        return number + " " + family.title()
    for path in (BACKEND, Path("tests/test_ai_access.py"), Path("tests/test_graph_draft.py"),
                 Path("frontend/src/HelpChat.tsx")):
        before = path.read_text(encoding="utf8")
        after = before.replace(old, new).replace(label(old), label(new))
        if path in (BACKEND, Path("frontend/src/HelpChat.tsx")) and after == before:
            raise ValueError("Model pin or label moved; manual review required")
        if after != before:
            path.write_text(after, encoding="utf8")


def main():
    pins = ast.literal_eval(next(line.split("=", 1)[1].strip() for line in
                                 BACKEND.read_text(encoding="utf8").splitlines() if line.startswith("MODELS = ")))
    with urlopen("https://developers.openai.com/api/docs/pricing.md", timeout=30) as response:
        rates = prices(response.read().decode())
    pending = []
    for family, old in pins.items():
        if FAMILY.fullmatch(old)[2] != family:
            raise ValueError("Unexpected model family")
        new = candidate(old, rates)
        print(f"{old}: {new or 'no eligible upgrade'}")
        if new:
            pending.append(new)
        if new and os.getenv("ALLOW_PROBE") == "yes" and new == os.environ["EXPECTED_MODEL"]:
            if not os.getenv("MODEL_TEST_KEY"):
                raise RuntimeError("Set MODEL_TEST_KEY in GitHub Actions for compatibility checks")
            probe(new, family)
            update(old, new)
            with open(os.environ["GITHUB_OUTPUT"], "a") as output:
                print("candidate=" + new, file=output)
            break
    if pending and os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("available=" + pending[0], file=output)


if __name__ == "__main__":
    main()
