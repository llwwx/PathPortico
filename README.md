# PathPortico

**Find Windows device names and case-normalization collisions in file inventories.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Validate POSIX-style relative file paths, Windows invalid characters/device names/trailing spaces, UTF-8 component length, UTF-16 path budget, Unicode NFC/casefold collision and file-versus-directory prefix conflicts.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
pathportico examples/clean.json
pathportico examples/flagged.json --json
```

Or run without installing: `python pathportico.py examples/clean.json`.

## Input contract

paths list strings; max_utf16_path optional default 240; max_utf8_component default 255. No filesystem changes. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from pathportico import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
paths: 3
violations: 0
exit: 0
```
### Flagged fixture

```text
paths: 5
violations: 3
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Conservative portability policy, not exact target filesystem emulation. Casefold and Unicode normalization intentionally flag aliases that may be legal on some filesystems.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Reference

The conservative portability policy builds on [Microsoft’s filename rules](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file). The path budget is user-configurable and not a claim of one universal filesystem limit.
