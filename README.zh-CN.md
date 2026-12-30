<div align="center">

<img src="assets/banner.zh-CN.svg" alt="PathPortico · Windows 保留名称、大小写/Unicode 文件与目录冲突、长度检查" width="100%">

**复制前检查 Git 路径在目标 Windows 目录下能否放得下。**

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PathPortico/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

**一分钟试跑** · Python 3.11+ · 在仓库根目录运行 · 只需标准库

相对路径可能合规，拼上目标目录却超长。`D:/release/` 占 11 个 UTF-16 单元，若上限为 21，文件路径只剩 10 个单元。

```bash
python pathportico.py examples/checkout.json --json
```

[输入](examples/checkout.json) → [完整报告](examples/checkout.report.json)，`REVIEW`，退出码 `1`。

输入

```json
{"paths":["lib/site.py","docs/🍵.md"],"checkout_root":"D:/release","max_utf16_path":21}
```

报告中的 `summary`

```json
{"paths":2,"violations":1,"root_utf16_units":11}
```

## 检查实际 Git 索引

在仓库根目录的 Bash 下运行 `git ls-files -z > tracked.bin`。将 `{"paths_file":"tracked.bin","checkout_root":"D:/release"}` 保存为同目录的 `check.json`，安装后运行 `pathportico check.json --json`。重定向应保留原始字节。清单须位于 JSON 目录内，使用 UTF-8 编码，每条路径以 NUL 结尾，文件最多 8,000,000 字节。`paths` 和 `paths_file` 二选一。

根目录末尾统一计一个分隔符。工具只测量这个前缀，不访问目标目录。示例中 `lib/site.py` 超出 1 个单元，`docs/🍵.md` 中的表情占 2 个单元，整条路径正好达标。`over_by` 表示至少要缩短多少个单元。

## 为什么用 PathPortico

- 大小写折叠后名称相同。
- 保留设备名阻碍检出。
- 不同 Unicode 表达映射到同一名称。

<img src="assets/concept.zh-CN.svg" alt="通过与复核样例的字段对照 · violations" width="100%">

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python pathportico.py examples/clean.json
python -m pip install .
pathportico examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
pathportico examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PathPortico 两组示例的终端输出及退出码 0 和 1" width="100%">

## 工作原理

按 POSIX 相对路径解析文件名。核对 Windows 禁用字符、设备名、末尾空格或句点、每段和整条路径的长度。再用 Unicode NFC 规范化和大小写折叠查找重名及文件与目录的前缀冲突。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "paths": 3,
  "violations": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
pathportico examples/clean.json --json > report.json
```

## 输入与输出

用 `paths` 提供非空相对文件路径数组，路径以 `/` 分隔。读取 Git 清单时改用 `paths_file`。`max_utf16_path` 默认是 240 个 UTF-16 编码单元，`max_utf8_component` 默认是每段 255 个 UTF-8 字节。输入文件只读。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `paths` | 数组 (3) | 数组 (5) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `paths` | `3` | `5` |
| `violations` | `0` | `3` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
pathportico [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

大小写折叠和 Unicode 规范化会把部分在目标文件系统上合法的路径识别为潜在冲突。这是一套保守的可移植性规则，不能精确模拟所有文件系统。

## 参考规范

保守的路径兼容性检查参考了 [Microsoft 的文件命名规则](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)。路径预算由使用者配置，不同文件系统的实际限制可能不同。

## 开发验证

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
