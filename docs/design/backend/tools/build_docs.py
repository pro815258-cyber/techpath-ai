"""Build 03-api-endpoints.md, 04-api-reference.md and the error table in
05-errors-and-validation.md from openapi.yaml, and check every example.

Run from the repo root:  python docs/design/backend/tools/build_docs.py
Needs:                   pip install pyyaml jsonschema
"""
import json
import pathlib
import re
import sys

import jsonschema
import yaml

HERE = pathlib.Path(__file__).resolve().parent.parent
SPEC = yaml.safe_load((HERE / "openapi.yaml").read_text(encoding="utf-8"))
SCHEMAS = SPEC["components"]["schemas"]
CODES = SPEC["x-error-codes"]
NOTE = "<!-- Generated from openapi.yaml by tools/build_docs.py. Edit openapi.yaml, not this file. -->\n"
COMMON = ["AUTH_TOKEN_MISSING", "AUTH_TOKEN_EXPIRED", "AUTH_TOKEN_INVALID", "AUTH_ACCOUNT_DISABLED",
          "FORBIDDEN", "MALFORMED_REQUEST", "RATE_LIMITED", "INTERNAL_ERROR"]


def resolve(node):
    """Follow a $ref to a shared response or example."""
    while "$ref" in node:
        target = SPEC
        for part in node["$ref"][2:].split("/"):
            target = target[part]
        node = target
    return node


def operations():
    for path, methods in SPEC["paths"].items():
        for method, op in methods.items():
            op["responses"] = {status: resolve(r) for status, r in op["responses"].items()}
            yield method.upper(), path, op


def check(schema, value, where):
    full = {**schema, "components": SPEC["components"]}
    errors = list(jsonschema.Draft202012Validator(full, format_checker=jsonschema.FormatChecker()).iter_errors(value))
    return [f"{where}: {'/'.join(map(str, e.path))}: {e.message}" for e in errors]


def examples(content):
    if "examples" in content:
        return {k: resolve(v)["value"] for k, v in content["examples"].items()}
    return {"": content["example"]} if "example" in content else {}


def deref(schema):
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[1]
        return name, SCHEMAS[name]
    return None, schema


def describe(schema):
    """Type of a field as short text."""
    if "oneOf" in schema:
        return " or ".join(describe(x) for x in schema["oneOf"])
    name, sch = deref(schema)
    if sch.get("enum"):
        return " \\| ".join("null" if v is None else f"`{v}`" for v in sch["enum"])
    kind = sch.get("type", "object")
    nullable = isinstance(kind, list)
    kind = kind[0] if nullable else kind
    if kind == "array":
        text = "array of " + describe(sch["items"])
    elif kind == "object":
        text = f"object `{name}`" if name else "object"
    else:
        text = {"uuid": "uuid", "date-time": "date-time", "date": "date", "email": "email", "uri": "URL"}.get(sch.get("format"), kind)
    return text + (" or null" if nullable else "")


def limits(schema):
    _, s = deref(schema)
    out = []
    lo, hi = s.get("minLength"), s.get("maxLength")
    if hi:
        out.append(f"{lo}-{hi} characters" if lo else f"up to {hi} characters")
    elif lo and lo > 1:
        out.append(f"at least {lo} characters")
    if "minimum" in s and "maximum" in s:
        out.append(f"{s['minimum']} to {s['maximum']}")
    if s.get("maxItems"):
        out.append(f"up to {s['maxItems']} items")
    if "default" in s:
        out.append(f"default {s['default']}")
    return ", ".join(out)


def rows(schema, prefix=""):
    """Rows of a field table. Inline objects are expanded; named ones are linked by name."""
    _, sch = deref(schema)
    for key, field in sch.get("properties", {}).items():
        need = "yes" if key in sch.get("required", []) else "no"
        notes = ". ".join(x for x in (field.get("description", ""), limits(field)) if x)
        yield f"| `{prefix}{key}` | {describe(field)} | {need} | {notes} |"
        inner = field["items"] if field.get("type") == "array" else field
        inner = inner["oneOf"][0] if "oneOf" in inner else inner
        if "$ref" not in inner and "properties" in inner:
            yield from rows(inner, f"{prefix}{key}{'[]' if field.get('type') == 'array' else ''}.")


def table(schema):
    return "| Field | Type | Required | Notes |\n|---|---|---|---|\n" + "\n".join(rows(schema)) + "\n"


def block(value):
    return "```json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n```\n"


def anchor(heading):
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def op_codes(op):
    return [c for r in op["responses"].values() for c in r.get("content", {}).get("application/json", {}).get("examples", {}) if c in CODES]


def main():
    problems, ops = [], list(operations())
    for method, path, op in ops:
        where = f"{method} {path}"
        for part in [op.get("requestBody", {})] + list(op["responses"].values()):
            for content in part.get("content", {}).values():
                for name, value in examples(content).items():
                    problems += check(content["schema"], value, f"{where} {name}")
    if problems:
        sys.exit("Examples do not match their schemas:\n" + "\n".join(problems))

    # ---------------------------------------------------------- 03 endpoints
    out = [NOTE, "# 3. API endpoints\n",
           f"{len(ops)} endpoints, grouped by module. Details of each one are in [04-api-reference.md](04-api-reference.md).\n",
           "- **Works with** says whether the endpoint uses the database only, or also calls the AI Service.",
           "- **New** marks an endpoint that [ARCHITECTURE.md section 8.1](../../../ARCHITECTURE.md#81-backend-public-api-flutter-and-dashboard) does not list. The reason is in [06-contract-review.md](06-contract-review.md#1-differences-from-architecturemd).",
           "- `*` marks a table that is not in the ERD of ARCHITECTURE.md section 5 yet.\n"]
    for tag in SPEC["tags"]:
        group = [x for x in ops if x[2]["tags"][0] == tag["name"]]
        out += [f"## {tag['name']}\n", "| Method | Path | Purpose | Role | Works with | Tables | Requirement | New |", "|---|---|---|---|---|---|---|---|"]
        for method, path, op in group:
            tables = ", ".join(f"`{t}`" if re.fullmatch(r"[a-z_]+\*?", t) else t for t in op["x-tables"]) or "-"
            link = anchor(f"{method} {path}")
            out.append(f"| {method} | [`{path}`](04-api-reference.md#{link}) | {op['summary']} | {op['x-role']} | {op['x-calls']} | {tables} | {op.get('x-source', '-')} | {'yes' if 'x-added' in op else ''} |")
        out.append("")
    (HERE / "03-api-endpoints.md").write_text("\n".join(out), encoding="utf-8", newline="\n")

    # ---------------------------------------------------------- 04 reference
    out = [NOTE, "# 4. API reference\n", "How to call every endpoint, with its request, response and errors. The machine-readable version is [openapi.yaml](openapi.yaml).\n",
           "## Conventions\n",
           "- **Format:** JSON in UTF-8, `snake_case` names. Only the CV upload uses `multipart/form-data`.",
           "- **Request headers:** `Content-Type: application/json` when there is a body. `Authorization: Bearer <access_token>` on every endpoint whose role is not Guest.",
           "- **Response headers:** `X-Request-Id` on every response. `Retry-After` (seconds) on 429.",
           "- **Dates:** ISO 8601 in UTC, for example `2026-12-23T10:15:00Z`. Month fields use `YYYY-MM`.",
           "- **Null and missing:** a response always has every field. An empty value is `null`, never a missing field.",
           "- **Unknown fields** in a request are a `VALIDATION_ERROR`.",
           "- **Lists that can grow** use `?limit=&cursor=` and return `next_cursor`, which is `null` on the last page.",
           "- **Skills** are always sent as `skill_id`, never as free text.\n",
           "### Errors every endpoint can return\n", "The tables under each endpoint do not repeat these.\n",
           "| HTTP | Code | When |", "|---|---|---|"]
    out += [f"| {CODES[c]['http']} | `{c}` | {CODES[c]['meaning']} |" for c in COMMON]
    out += ["\nGuest endpoints never return the `AUTH_TOKEN_*` codes. The error body is described in [05-errors-and-validation.md](05-errors-and-validation.md).\n", "## Contents\n"]
    for tag in SPEC["tags"]:
        out.append(f"- [{tag['name']}](#{anchor(tag['name'])})")
    out.append("- [Shared objects](#shared-objects)\n")
    named = set()

    def collect(node):
        if isinstance(node, dict):
            if "$ref" in node and "/schemas/" in node["$ref"]:
                name = node["$ref"].rsplit("/", 1)[1]
                if name not in named:
                    named.add(name)
                    collect(SCHEMAS[name])
            for v in node.values():
                collect(v)
        elif isinstance(node, list):
            for v in node:
                collect(v)

    for tag in SPEC["tags"]:
        out.append(f"## {tag['name']}\n")
        for method, path, op in ops:
            if op["tags"][0] != tag["name"]:
                continue
            out += [f"### {method} {path}\n", f"**{op['summary']}.** {op['description']}\n",
                    f"Role: **{op['x-role']}** · Used by: {op['x-used-by']} · Works with: {op['x-calls']}\n"]
            if op.get("x-rules"):
                out += [f"- {r}" for r in op["x-rules"]] + [""]
            if op.get("parameters"):
                out += ["**Parameters**\n", "| Name | In | Type | Required | Notes |", "|---|---|---|---|---|"]
                for p in op["parameters"]:
                    notes = ". ".join(x for x in (p.get("description", ""), limits(p["schema"])) if x)
                    out.append(f"| `{p['name']}` | {p['in']} | {describe(p['schema'])} | {'yes' if p['required'] else 'no'} | {notes} |")
                out.append("")
            for kind, content in op.get("requestBody", {}).get("content", {}).items():
                out += [f"**Request body** (`{kind}`)\n", table(content["schema"])]
                collect({k: v for k, v in deref(content["schema"])[1].items()})
                for name, value in examples(content).items():
                    out += [f"Example{': ' + name.replace('_', ' ') if name else ''}\n", block(value)]
            for status, r in op["responses"].items():
                if status[0] != "2":
                    continue
                content = r.get("content", {}).get("application/json")
                if not content:
                    out.append(f"**Response {status}**: " + ("the file" if r.get("content") else "no body") + "\n")
                    continue
                name = deref(content["schema"])[0]
                collect(content["schema"])
                out.append(f"**Response {status}**: [`{name}`](#{name.lower()})\n")
                for label, value in examples(content).items():
                    out += [f"Example{': ' + label.replace('_', ' ') if label else ''}\n", block(value)]
            own = [c for c in op_codes(op) if c not in COMMON or (op["x-role"] == "Guest" and c == "AUTH_ACCOUNT_DISABLED")]
            if own:
                out += ["**Errors**\n", "| HTTP | Code | When |", "|---|---|---|"]
                out += [f"| {CODES[c]['http']} | `{c}` | {CODES[c]['meaning']} |" for c in own] + [""]
    out += ["## Shared objects\n"]
    for name, sch in SCHEMAS.items():
        if name not in named or name == "Error":
            continue
        out.append(f"### {name}\n")
        if sch.get("description"):
            out.append(sch["description"] + "\n")
        out.append(f"One of: {describe(sch)}\n" if sch.get("enum") else table(sch))
    (HERE / "04-api-reference.md").write_text("\n".join(out), encoding="utf-8", newline="\n")

    # ---------------------------------------------------------- 05 error table
    target = HERE / "05-errors-and-validation.md"
    lines = ["| HTTP | Code | When | What the app does |", "|---|---|---|---|"]
    lines += [f"| {v['http']} | `{c}` | {v['meaning']} | {v['app']} |" for c, v in sorted(CODES.items(), key=lambda kv: (kv[1]["http"], kv[0]))]
    text = target.read_text(encoding="utf-8")
    text, count = re.subn(r"(<!-- error-table:start -->\n).*?(<!-- error-table:end -->)", lambda m: m[1] + "\n".join(lines) + "\n" + m[2], text, flags=re.S)
    if count != 1:
        sys.exit("05-errors-and-validation.md: error-table markers not found")
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(ops)} endpoints, {len(CODES)} error codes, all examples valid")


if __name__ == "__main__":
    main()
