**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/PathPortico/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="PathPortico · How much room does the root leave?" width="100%">

**Check a Git path list for checkout length, reserved names and collisions before moving it to Windows.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

A relative path can fit while its destination is too long. Adding `D:/release/` costs 11 UTF-16 units, leaving 10 for each tracked path under a 21-unit policy.

From the checkout with Python 3.11 or later

```bash
python pathportico.py examples/checkout.json --json
```

[Input](examples/checkout.json) → [Full report](examples/checkout.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="The checkout root costs 11 UTF-16 units. lib/site.py needs 11 more, one above the configured limit of 21." width="100%">

> Try a shorter checkout root, then inspect the remaining violations. A supplementary Unicode character counts as two UTF-16 units.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"paths":["lib/site.py","docs/🍵.md"],"checkout_root":"D:/release","max_utf16_path":21}
```

Reported `summary`

```json
{"paths":2,"violations":1,"root_utf16_units":11}
```

</details>

## Check a real Git index

Run `git ls-files -z > tracked.bin` in Bash from the repository root. Save `{"paths_file":"tracked.bin","checkout_root":"D:/release"}` as `check.json` alongside it, then run `pathportico check.json --json` after installation. Use byte-preserving redirection. The inventory must be UTF-8, NUL terminated, at most 8,000,000 bytes, and inside the JSON directory. Supply exactly one of `paths` and `paths_file`.

The checker counts one separator after the root. It only measures this prefix and never opens it. In the example `lib/site.py` exceeds the limit by one, while the emoji in `docs/🍵.md` consumes two units and the path fits exactly. `over_by` reports how much shorter an overlong destination needs to be.

## Why PathPortico?

- Case folding merges distinct names.
- A reserved device name blocks checkout.
- Unicode aliases collide.

## How it works

Validate POSIX-style relative file paths, Windows invalid characters/device names/trailing spaces, UTF-8 component length, UTF-16 path budget, Unicode NFC/casefold collision and file-versus-directory prefix conflicts.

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

<img src="assets/demo.svg" alt="PathPortico terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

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

paths list strings; max_utf16_path optional default 240; max_utf8_component default 255. To read a Git inventory, replace `paths` with `paths_file`. Input files are read only.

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

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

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
