<div align="center">

<img src="assets/banner.svg" alt="PathPortico · Find Windows device names and case-normalization collisions in file inventories." width="100%">

**Find Windows device names and case-normalization collisions in file inventories.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PathPortico/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why PathPortico?

- Case folding merges distinct names.
- A reserved device name blocks checkout.
- Unicode aliases collide.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · violations" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python pathportico.py examples/clean.json
python -m pip install .
pathportico examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
pathportico examples/flagged.json
```

<img src="assets/demo.svg" alt="PathPortico terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Validate POSIX-style relative file paths, Windows invalid characters/device names/trailing spaces, UTF-8 component length, UTF-16 path budget, Unicode NFC/casefold collision and file-versus-directory prefix conflicts.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from pathportico import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["paths"][0] = "CON.txt"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "paths": 3,
  "violations": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
pathportico examples/clean.json --json > report.json
```

## Input and output

paths list strings; max_utf16_path optional default 240; max_utf8_component default 255. No filesystem changes.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `paths` | array (3) | array (5) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `paths` | `3` | `5` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
pathportico [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Conservative portability policy, not exact target filesystem emulation. Casefold and Unicode normalization intentionally flag aliases that may be legal on some filesystems.

## Reference

The conservative portability policy builds on [Microsoft’s filename rules](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file). The path budget is user-configurable and not a claim of one universal filesystem limit.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
