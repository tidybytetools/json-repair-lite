#!/usr/bin/env python3
"""json-repair-lite (MIT): repair broken or incomplete JSON, including output from language models.

The converter uses the json-repair library and the Python standard library. The MCP
server (json_repair_lite_mcp.py) is optional: install it with  pip install "json-repair-lite[mcp]".

Need it at scale or from an AI agent? Use the Apify version:
https://apify.com/tidybytetools/json-repair
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys

from json_repair import repair_json

__version__ = "1.1.1"
APIFY_URL = "https://apify.com/tidybytetools/json-repair"
PRO_LINE = f"Need it at scale or from an AI agent? Use the Apify version: {APIFY_URL}"
MCP_HELP = 'The MCP server needs the optional "mcp" package. Install it with:  pip install "json-repair-lite[mcp]"'


def _reject_constant(value: str):
    raise ValueError(f"Invalid JSON constant: {value}")


def _loads_ok(text: str):
    try:
        return True, json.loads(text, parse_constant=_reject_constant)
    except Exception:
        return False, None


_NONFINITE = re.compile(
    r"""(\"[^\"\\]*(?:\\[\s\S][^\"\\]*)*\"|'[^'\\]*(?:\\[\s\S][^'\\]*)*'|/\*[\s\S]*?(?:\*/|\Z)|//[^\n]*|\#[^\n]*)"""
    r"""|(?<![A-Za-z0-9_$])(?:[+-]?Infinity|NaN)(?![A-Za-z0-9_$])"""
)


def _replace_nonfinite(raw: str) -> str:
    return _NONFINITE.sub(lambda m: m.group(1) if m.group(1) is not None else "null", raw)


def _sanitize_nonfinite(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, list):
        return [_sanitize_nonfinite(v) for v in value]
    if isinstance(value, dict):
        return {k: _sanitize_nonfinite(v) for k, v in value.items()}
    return value


def _clean(text: str) -> str:
    raw = (text or "").strip()
    if raw.startswith("\ufeff"):
        raw = raw.lstrip("\ufeff").strip()
    return raw


# --- Finding the JSON values in a piece of text -------------------------------------------
# One pass over the text that only looks at strings, comments and brackets. It tells us where each
# top-level value starts and ends, whether the last one was cut off, and what the cut-off looked like.

_OPEN = re.compile(r"[{\[]")
_TOKEN = re.compile(
    r"""\"[^\"\\]*(?:\\[\s\S][^\"\\]*)*(\")?"""      # "double quoted" (group 1 = closing quote)
    r"""|'[^'\\]*(?:\\[\s\S][^'\\]*)*(')?"""          # 'single quoted' (group 2 = closing quote)
    r"""|/\*[\s\S]*?(?:\*/|\Z)"""                      # /* comment */
    r"""|//[^\n]*|\#[^\n]*"""                          # // comment and # comment
    r"""|[{}\[\]]"""                                   # brackets
)
_SEPARATOR_ONLY = re.compile(r"^(?:\s|,|;|```[A-Za-z0-9_-]*)*$")
_TRAILING_COMMA = re.compile(r"(\"[^\"\\]*(?:\\[\s\S][^\"\\]*)*\")|,(\s*[}\]])")


class _Scan:
    __slots__ = ("pieces", "stack", "last_str")

    def __init__(self):
        self.pieces = []      # (start, end, closed) for every top-level { } or [ ] value
        self.stack = []       # brackets still open at the end of the text
        self.last_str = None  # (start, end, closed) of the last string in the last, unclosed value


def _scan(raw: str) -> _Scan:
    sc = _Scan()
    pos = 0
    while True:
        m = _OPEN.search(raw, pos)
        if not m:
            return sc
        start = m.start()
        stack = [m.group()]
        last_str = None
        end = None
        for t in _TOKEN.finditer(raw, m.end()):
            c = t.group()[0]
            if c == "{" or c == "[":
                stack.append(c)
            elif c == "}" or c == "]":
                stack.pop()
                if not stack:
                    end = t.end()
                    break
            elif c == '"' or c == "'":
                last_str = (t.start(), t.end(), t.lastindex is not None)
        if end is None:
            sc.pieces.append((start, len(raw), False))
            sc.stack, sc.last_str = stack, last_str
            return sc
        sc.pieces.append((start, end, True))
        pos = end


def _clean_gaps(raw: str, pieces) -> bool:
    """True when only whitespace, commas or code fences sit between the top-level values."""
    for (_, e1, _), (s2, _, _) in zip(pieces, pieces[1:]):
        if not _SEPARATOR_ONLY.match(raw[e1:s2]):
            return False
    return True


def _patch_tail(raw: str, sc: _Scan):
    """Handle a cut-off after a key: {"a": 1, "b":  or  {"a": 1, "b"  or  {"a": 1, "b
    Returns (text, truncated)."""
    if not sc.pieces or sc.pieces[-1][2]:
        return raw, False
    start = sc.pieces[-1][0]
    ls = sc.last_str
    if sc.stack and sc.stack[-1] == "{" and ls:
        s, e, closed = ls
        before = raw[start:s].rstrip()[-1:]
        after = raw[e:] if closed else ""
        if before in ("{", ",") and re.fullmatch(r"\s*:?\s*", after):
            if closed:
                return raw[:e] + ": null", True
            return raw[:s], True
    return raw, True


def _fast_trailing_commas(raw: str):
    """Most broken JSON from big exports only has commas in front of a closing bracket. Take
    those out (never inside a string) and let the normal parser read it."""
    if "," not in raw:
        return False, None
    fixed = _TRAILING_COMMA.sub(r"\1\2", raw)
    if fixed == raw:
        return False, None
    return _loads_ok(fixed)


def _record(value, repaired: bool, truncated: bool = False) -> dict:
    value = _sanitize_nonfinite(value)
    return {
        "wasValid": not repaired,
        "repaired": repaired,
        "value": value,
        "text": json.dumps(value, ensure_ascii=False, allow_nan=False),
        "truncated": truncated,
    }


def repair_one(text: str, _scan_hint: _Scan | None = None) -> dict:
    """Repair one JSON value. Raises ValueError if the text holds several separate values
    (such as JSON Lines): use repair_text() for those, so nothing is dropped."""
    raw = _clean(text)
    if not raw:
        raise ValueError("The JSON text is empty.")
    ok, value = _loads_ok(raw)
    if ok:
        return _record(value, False)
    normalized = _replace_nonfinite(raw)
    if normalized != raw:
        ok, value = _loads_ok(normalized)
        if ok:
            return _record(value, True)
    ok, value = _fast_trailing_commas(normalized)
    if ok:
        return _record(value, True)
    sc = _scan_hint if (_scan_hint is not None and normalized == raw) else _scan(normalized)
    warnings = []
    if len(sc.pieces) > 1:
        if _clean_gaps(normalized, sc.pieces):
            raise ValueError(
                f"This text holds {len(sc.pieces)} separate JSON values (for example JSON Lines). "
                "Use repair_text() to get all of them."
            )
        warnings.append(
            f"The text holds {len(sc.pieces)} separate JSON values with other text between them; "
            "only one is returned. Put each value on its own line and use JSON Lines mode to get all of them."
        )
    patched, truncated = _patch_tail(normalized, sc)
    try:
        value = repair_json(patched, return_objects=True, skip_json_loads=True)
    except Exception as e:
        raise ValueError(f"Could not repair this JSON: {e}") from e
    if isinstance(value, str) and not value.strip():
        raise ValueError("Could not repair this JSON.")
    try:
        rec = _record(value, True, truncated)
    except (TypeError, ValueError) as e:
        raise ValueError(f"The repair step did not produce valid JSON: {e}") from e
    if warnings:
        rec["warnings"] = warnings
    return rec


def _plan(raw: str, force_lines: bool):
    """Work out the separate documents in the text. Returns (documents, scans, format)."""
    if force_lines:
        return [ln.strip() for ln in raw.splitlines() if ln.strip()], None, "jsonl"
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if len(lines) > 1 and all(_loads_ok(ln)[0] for ln in lines):
        return lines, None, "jsonl"           # clean JSON Lines: nothing to repair
    sc = _scan(raw)
    if len(sc.pieces) > 1 and _clean_gaps(raw, sc.pieces):
        return [raw[s:e] for s, e, _ in sc.pieces], None, "jsonl"
    return [raw], [sc], "json"


def split_documents(text: str, force_lines: bool) -> list[str]:
    raw = _clean(text)
    if not raw:
        return []
    if force_lines:
        return _plan(raw, True)[0]
    if _loads_ok(raw)[0]:
        return [raw]
    docs, scans, _ = _plan(raw, False)
    if scans is None:
        return docs
    # One value (or values with prose between them). If it cannot be repaired as a whole
    # and there are several lines, try each line on its own.
    try:
        repair_one(raw, scans[0])
        return [raw]
    except ValueError:
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        return lines if len(lines) > 1 else [raw]


def repair_text(text: str, json_lines: bool = False) -> dict:
    raw = _clean(text)
    if not raw:
        raise ValueError("The JSON text is empty.")
    fmt = "json"
    scans = None
    if json_lines:
        docs, _, fmt = _plan(raw, True)
    else:
        ok, value = _loads_ok(raw)
        if ok:
            return {"count": 1, "failed": 0, "format": "json", "warnings": [],
                    "documents": [dict(_record(value, False), ok=True, index=1)]}
        docs, scans, fmt = _plan(raw, False)
    if not docs:
        raise ValueError("The JSON text is empty.")
    results = []
    errors = 0
    warnings = []
    for i, doc in enumerate(docs, start=1):
        try:
            rec = repair_one(doc, scans[0] if scans else None)
            rec["ok"] = True
            rec["index"] = i
            warnings.extend(rec.get("warnings", []))
            results.append(rec)
        except Exception as e:
            errors += 1
            results.append({"ok": False, "index": i, "error": str(e)})
    if scans is not None and errors and len(docs) == 1:
        # The whole text could not be repaired as one value. If it has several lines, try each line.
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if len(lines) > 1:
            return repair_text("\n".join(lines), json_lines=True)
    return {
        "count": len(results),
        "failed": errors,
        "format": fmt if len(results) > 1 else "json",
        "warnings": warnings,
        "documents": results,
    }


def run_mcp():
    """Start the stdio MCP server (needs the optional mcp package)."""
    try:
        import json_repair_lite_mcp
    except ImportError as e:
        print(f"error: {MCP_HELP}\n({e})", file=sys.stderr)
        return 1
    json_repair_lite_mcp.main()
    return 0


def mcp_main():
    """Entry point for the json-repair-lite-mcp command: friendly message if the extra is missing."""
    return run_mcp()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["mcp"]:
        return run_mcp()
    p = argparse.ArgumentParser(
        prog="json-repair-lite",
        description="Repair broken or incomplete JSON, including output from language models. JSON Lines (one value per line) is found automatically and every record is kept. Run `json-repair-lite mcp` to start the MCP server (needs pip install \"json-repair-lite[mcp]\"; to read a file named mcp, use ./mcp).",
        epilog=PRO_LINE,
    )
    p.add_argument("file", nargs="?", help="input file (default: stdin)")
    p.add_argument("--json-lines", action="store_true", help="treat each non-empty line as its own JSON document (found automatically in most cases)")
    p.add_argument("--json", action="store_true", help="machine-readable envelope: {ok, count, failed, format, warnings, documents}")
    p.add_argument("--indent", type=int, default=2)
    p.add_argument("-q", "--quiet", action="store_true", help="don't print the one-line note about the Apify version")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    try:
        text = open(a.file, encoding="utf-8-sig").read() if a.file else sys.stdin.read()
        bundle = repair_text(text, json_lines=a.json_lines)
        failed = bundle["failed"]
        if a.json:
            out = {"ok": failed == 0, **bundle}
            print(json.dumps(out, indent=a.indent, ensure_ascii=False, allow_nan=False))
        else:
            for w in bundle.get("warnings", []):
                print(f"warning: {w}", file=sys.stderr)
            if bundle["count"] == 1:
                rec = bundle["documents"][0]
                if not rec.get("ok"):
                    raise ValueError(rec["error"])
                print(json.dumps(rec["value"], indent=a.indent, ensure_ascii=False, allow_nan=False))
                if rec.get("truncated"):
                    print("note: the input looked cut off, so the end of the JSON was completed.", file=sys.stderr)
            else:
                # JSON Lines: one compact document per line
                for rec in bundle["documents"]:
                    if rec.get("ok"):
                        print(rec["text"])
                    else:
                        print(json.dumps({"ok": False, "index": rec["index"], "error": rec["error"]}, ensure_ascii=False))
        if not a.quiet and not a.json and sys.stderr.isatty():
            print(PRO_LINE, file=sys.stderr)
        return 1 if failed else 0
    except Exception as e:
        if getattr(a, "json", False):
            print(json.dumps({"ok": False, "error": str(e)}))
            return 1
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
