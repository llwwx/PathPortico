"""Find Windows device names and case-normalization collisions in file inventories."""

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


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "PathPortico"
TAGLINE = "Find Windows device names and case-normalization collisions in file inventories."


def _inventory(data, base_dir):
    """Load an unquoted UTF-8, NUL-terminated inventory such as git ls-files -z."""
    if "paths_file" not in data:
        return data["paths"]
    if "paths" in data:
        raise ValueError("choose paths or paths_file, not both")
    filename = data["paths_file"]
    if (
        not isinstance(filename, str)
        or any(c in filename for c in ("\\", ":", "\0"))
        or any(p in ("", ".", "..") for p in filename.split("/"))
    ):
        raise ValueError("paths_file must be a relative path")
    root = base_dir.resolve()
    source = (root / filename).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise ValueError("paths_file must be a file inside the input directory")
    with source.open("rb") as stream:
        raw = stream.read(8_000_001)
    if len(raw) > 8_000_000 or not raw.endswith(b"\0"):
        raise ValueError("expected NUL-terminated paths_file up to 8000000 bytes")
    return raw[:-1].decode("utf8").split("\0")


def _utf16(text):
    return len(text.encode("utf-16-le")) // 2


def analyze(data, base_dir):
    import unicodedata

    rr = _inventory(data, base_dir)
    root_units = 0
    if "checkout_root" in data:
        root = data["checkout_root"]
        if not isinstance(root, str) or not root.strip() or "\0" in root:
            raise ValueError("checkout_root must be a nonempty path")
        root_units = _utf16(root.rstrip("/\\")) + 1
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

        length = root_units + _utf16(p)
        if length > limit:
            issue("path_length")
            if root_units:
                issues[-1].update(utf16_units=length, over_by=length - limit)
        for c in parts:
            if c in ("", ".", "..") or any(ord(x) < 32 or x in '<>:"|?*\\' for x in c):
                issue("invalid_component", c)
            if c.rstrip(" .") != c or c.split(".")[0].rstrip(" ").upper() in reserved:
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
    summary = {"paths": len(rr), "violations": len(issues)}
    if root_units:
        summary["root_utf16_units"] = root_units
    return report(not issues, summary, {"violations": issues})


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
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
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
