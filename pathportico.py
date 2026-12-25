"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PathPortico"
TAGLINE = "Find Windows device names and case-normalization collisions in file inventories."


def analyze(data, base_dir):
    import unicodedata

    rr = data["paths"]
    limit = integer(data.get("max_utf16_path", 240), 1, 32767)
    component = integer(data.get("max_utf8_component", 255), 1, 1024)
    if not isinstance(rr, list) or not rr or any(not isinstance(x, str) or not x for x in rr):
        raise ValueError("invalid path list")
    reserved = {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *[f"COM{i}" for i in "123456789¹²³"],
        *[f"LPT{i}" for i in "123456789¹²³"],
    }
    issues = []
    full = {}
    directories = {}
    for p in rr:
        parts = p.split("/")
        norm = tuple(unicodedata.normalize("NFC", c).casefold() for c in parts)

        def issue(reason, part=None, other=None, p=p):
            issues.append({"path": p, "reason": reason, "component": part, "other": other})

        if len(p.encode("utf-16-le")) // 2 > limit:
            issue("path_length")
        for c in parts:
            if c in ("", ".", "..") or any(ord(x) < 32 or x in '<>:"|?*\\' for x in c):
                issue("invalid_component", c)
            if c.rstrip(" .") != c or c.split(".")[0].upper() in reserved:
                issue("windows_reserved", c)
            if len(c.encode("utf8")) > component:
                issue("component_length", c)
        if norm in full:
            issue("case_or_unicode_collision", other=full[norm])
        else:
            full[norm] = p
        for j in range(1, len(parts)):
            prefix = norm[:j]
            raw = "/".join(parts[:j])
            if prefix in directories and directories[prefix] != raw:
                issue("directory_alias", other=directories[prefix])
            else:
                directories[prefix] = raw
    for k in sorted(full.keys() & directories.keys()):
        issues.append(
            {
                "path": full[k],
                "reason": "file_directory_conflict",
                "component": None,
                "other": directories[k],
            }
        )
    return report(not issues, {"paths": len(rr), "violations": len(issues)}, {"violations": issues})


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
