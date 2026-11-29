# Extending PyRift: Plugin Author Guide

This guide walks you through building a production-quality PyRift plugin
from scratch — a package that adds its own rules, integrates with the
`list-plugins` command, ships tests using `pyrift.testing`, and passes CI.

For a working template repository see
[pyrift-example-plugin](https://github.com/BHUVANSH855/pyrift-example-plugin).

---

## Overview

PyRift discovers third-party rules automatically through Python
[entry points](https://packaging.python.org/en/latest/specifications/entry-points/).
Your plugin is an ordinary Python package that:

1. Declares a `pyrift.rules` entry point so PyRift loads your rules.
2. Optionally declares a `pyrift.manifest` entry point so `pyrift list-plugins`
   can display metadata about your plugin.
3. Imports from `pyrift`'s stable public API only — see
   [api-stability.md](api-stability.md).

No PyRift internals need touching. No fork required.

---

## Table of contents

1. [Package layout](#package-layout)
2. [Writing a rule](#writing-a-rule)
3. [Registering the entry points](#registering-the-entry-points)
4. [Adding a PluginManifest](#adding-a-pluginmanifest)
5. [Testing with pyrift.testing](#testing-with-pyrifttesting)
6. [Custom runtimes](#custom-runtimes)
7. [TargetConfig filtering](#targetconfig-filtering)
8. [Naming conventions](#naming-conventions)
9. [CI setup](#ci-setup)
10. [Publishing to PyPI](#publishing-to-pypi)

---

## Package layout

```
pyrift-myplugin/
├── pyproject.toml
├── README.md
├── src/
│   └── pyrift_myplugin/
│       ├── __init__.py
│       ├── manifest.py      # optional — PluginManifest instance
│       └── rules.py         # your rule classes
└── tests/
    └── test_rules.py
```

Using a `src/` layout is recommended but not required. PyRift imposes
no constraints on your internal structure.

---

## Writing a rule

Every rule is a class that inherits from `pyrift.BaseRule` and implements
`check()`.

```python
# src/pyrift_myplugin/rules.py
from __future__ import annotations

import ast
from typing import Any

from pyrift import BaseRule, Finding, Severity


class MyFirstRule(BaseRule):
    """Detect usage of a deprecated API."""

    rule_id = "MYP001"
    title = "my_deprecated_function() removed in Python 3.12"
    runtime = "cpython"           # "cpython" | "pypy" | "both" | custom string
    category = "compatibility"    # default; free-form string
    severity = Severity.WARNING

    def check(
        self,
        node: ast.AST,
        filename: str,
        target_config: Any = None,
    ) -> list[Finding]:
        findings = []
        for n in ast.walk(node):
            if (
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "my_deprecated_function"
            ):
                findings.append(
                    Finding(
                        file=filename,
                        line=n.lineno,
                        col=n.col_offset,
                        rule_id=self.rule_id,
                        title=self.title,
                        severity=self.severity,
                    )
                )
        return findings


def get_rules() -> list[BaseRule]:
    """Return every rule this plugin provides.

    PyRift calls this function at startup via the ``pyrift.rules``
    entry point.  Return one instance per rule class.
    """
    return [MyFirstRule()]
```

### Rules PyRift enforces on every `BaseRule` subclass

- **No `__init__`**: PyRift stores a single shared instance of each rule and
  reuses it across all files in a scan. An `__init__` override is detected at
  import time and raises `TypeError` immediately. Use class-level attributes
  for configuration.
- **Return `[]` when unsure**: a false negative is safer than a false positive.
- **AST only**: never execute code, open files, or make network calls inside
  `check()`.

---

## Registering the entry points

In `pyproject.toml`, declare your entry point under `pyrift.rules`:

```toml
[project]
name = "pyrift-myplugin"
version = "0.1.0"
dependencies = ["pyrift>=0.9.3"]

[project.entry-points."pyrift.rules"]
myplugin = "pyrift_myplugin.rules:get_rules"
```

The key (`myplugin`) is the **entry-point name** — a short slug that
uniquely identifies your plugin. It appears in log messages and in
`pyrift list-plugins` output.

After installing your package (`pip install -e .`), run:

```bash
pyrift scan .
```

Your rules are picked up automatically alongside PyRift's built-in rules.

---

## Adding a PluginManifest

A `PluginManifest` lets `pyrift list-plugins` show rich metadata about your
plugin and lets PyRift warn users when your plugin requires a newer PyRift
than is installed.

```python
# src/pyrift_myplugin/manifest.py
from pyrift import PluginManifest

MANIFEST = PluginManifest(
    name="pyrift-myplugin",
    version="0.1.0",
    runtime="cpython",
    description="Detect deprecated CPython APIs removed in 3.12.",
    author="Your Name <you@example.com>",
    min_pyrift_version="0.9.3",
    url="https://github.com/you/pyrift-myplugin",
)
```

Register it in `pyproject.toml` under the `pyrift.manifest` group:

```toml
[project.entry-points."pyrift.manifest"]
myplugin = "pyrift_myplugin.manifest:MANIFEST"
```

The entry-point name must match the one you used for `pyrift.rules`.

After installing, running `pyrift list-plugins` shows:

```
Installed PyRift plugins
========================================

myplugin  (pyrift-myplugin 0.1.0)
  runtime     : cpython
  description : Detect deprecated CPython APIs removed in 3.12.
  author      : Your Name <you@example.com>
  url         : https://github.com/you/pyrift-myplugin
  requires    : pyrift >= 0.9.3
```

### `PluginManifest` fields

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Human-readable plugin name (usually the PyPI package name) |
| `version` | `str` | Plugin version string |
| `runtime` | `str` | Target runtime (e.g. `"cpython"`, `"graalpy"`) |
| `description` | `str` | One-line description shown in `list-plugins` |
| `author` | `str` | Maintainer name and optional email |
| `min_pyrift_version` | `str` | Minimum PyRift version required (e.g. `"0.9.3"`) |
| `url` | `str` | Project URL (GitHub, PyPI, docs) |
| `extra` | `dict[str, str]` | Arbitrary additional metadata |

All fields default to `""` / `{}`. The manifest is entirely optional —
PyRift works without it.

---

## Testing with pyrift.testing

`pyrift.testing` provides helpers designed for plugin test suites.
Import from the top-level package:

```python
from pyrift import (
    assert_finding_at,
    assert_no_findings,
    make_target,
    run,
    run_on_file,
)
```

### `run(rule, source)` — test a rule against a source string

```python
from pyrift import assert_finding_at, assert_no_findings, run
from pyrift_myplugin.rules import MyFirstRule

rule = MyFirstRule()


def test_flags_deprecated_call():
    source = "my_deprecated_function(x, y)"
    findings = run(rule, source)
    assert_finding_at(findings, line=1)


def test_no_finding_on_unrelated_call():
    source = "print('hello')"
    findings = run(rule, source)
    assert_no_findings(findings)
```

`run()` accepts dedented source strings — leading indentation is stripped
before parsing, so you can inline multiline snippets naturally:

```python
def test_nested_call():
    source = """
        def f():
            my_deprecated_function()
    """
    findings = run(rule, source)
    assert_finding_at(findings, line=3)
```

### `run_on_file(rule, path)` — test against a real file

```python
import pathlib
from pyrift import assert_finding_at, run_on_file
from pyrift_myplugin.rules import MyFirstRule

def test_real_file(tmp_path):
    p = tmp_path / "sample.py"
    p.write_text("my_deprecated_function()\n")
    findings = run_on_file(MyFirstRule(), p)
    assert_finding_at(findings, line=1)
```

### `make_target(...)` — test runtime/version filtering

When your rule inspects `target_config`, use `make_target()` to build a
`TargetConfig` without constructing it by hand:

```python
from pyrift import make_target, run, assert_finding_at, assert_no_findings
from pyrift_myplugin.rules import MyFirstRule

rule = MyFirstRule()

def test_skips_when_runtime_mismatch():
    # rule targets "cpython"; passing "pypy" should produce no findings
    # (rule authors are responsible for checking target_config themselves)
    target = make_target(runtime="pypy")
    findings = run(rule, "my_deprecated_function()", target_config=target)
    # assert depends on how your rule uses target_config
    assert isinstance(findings, list)

def test_respects_version_range():
    target = make_target(python_min="3.12")
    findings = run(rule, "my_deprecated_function()", target_config=target)
    assert_finding_at(findings, line=1)
```

`make_target()` parameters:

| Parameter | Type | Meaning |
|---|---|---|
| `python_min` | `str \| None` | Minimum Python version, e.g. `"3.10"` |
| `python_max` | `str \| None` | Maximum Python version, e.g. `"3.13"` |
| `runtime` | `str \| None` | Runtime name, e.g. `"cpython"`, `"graalpy"` |

### `assert_finding_at` and `assert_no_findings`

```python
assert_finding_at(findings, line=3)           # finding on line 3
assert_finding_at(findings, line=3, col=4)    # exact position
assert_no_findings(findings)                  # list must be empty
```

Both raise `AssertionError` with a readable message on failure — you get the
full findings list in the error so debugging is easy.

---

## Custom runtimes

Plugins can target any runtime that PyRift doesn't know about natively.
Set `runtime` to any lowercase string:

```python
class GraalPyRule(BaseRule):
    rule_id = "GRP001"
    title = "f-string syntax not supported on GraalPy < 23.1"
    runtime = "graalpy"          # arbitrary lowercase string
    severity = Severity.WARNING

    def check(self, node, filename, target_config=None):
        ...
```

Users filter to your rules with `--runtime`:

```bash
pyrift scan . --runtime graalpy
```

To convert a runtime string to a `Runtime` enum member (or leave it as a
string for plugin-defined runtimes), use `runtime_from_str`:

```python
from pyrift import runtime_from_str, Runtime

runtime_from_str("cpython")   # → Runtime.CPYTHON
runtime_from_str("graalpy")   # → "graalpy"  (plain str, no ValueError)
```

---

## TargetConfig filtering

`target_config` is passed to `check()` when PyRift has project target
information (from `pyproject.toml` or CLI flags). It may be `None`.

Always guard:

```python
def check(self, node, filename, target_config=None):
    if target_config is not None:
        # check if this runtime is targeted
        if not target_config.allows_runtime(self.runtime):
            return []
    ...
```

`TargetConfig` attributes relevant to plugin authors:

| Attribute | Type | Meaning |
|---|---|---|
| `runtime` | `Runtime \| str \| None` | Target runtime from CLI or config |
| `minimum` | `PythonVersion \| None` | Minimum supported Python version |
| `maximum` | `PythonVersion \| None` | Maximum supported Python version |

`TargetConfig` is not re-exported from `pyrift` — import it only for type
annotations, using `TYPE_CHECKING`:

```python
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pyrift.targets import TargetConfig
```

---

## Naming conventions

| Item | Convention | Example |
|---|---|---|
| PyPI package | `pyrift-<runtime>` | `pyrift-graalpy` |
| Import package | `pyrift_<runtime>` | `pyrift_graalpy` |
| Entry-point name | short slug | `graalpy` |
| Rule ID prefix | 3 unique uppercase letters | `GRP` |
| Rule IDs | prefix + zero-padded digits | `GRP001`, `GRP042` |
| `runtime` attribute | lowercase string | `"graalpy"` |

### Prefix conflicts

PyRift warns at startup if two plugins register rules with the same 3-letter
prefix. Built-in prefixes `CPY` and `PPY` are reserved. Choose a prefix
unique to your project. Coordinate via GitHub issues or PyRift Discussions.

---

## CI setup

A minimal GitHub Actions workflow for your plugin:

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.9", "3.10", "3.11", "3.12", "3.13"]

    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install
        run: pip install -e ".[dev]"

      - name: Ruff
        run: ruff check .

      - name: Mypy
        run: mypy src/

      - name: Tests
        run: pytest -q

      - name: Smoke-test with PyRift
        run: pyrift scan src/
```

Add a `[project.optional-dependencies]` section in `pyproject.toml`:

```toml
[project.optional-dependencies]
dev = [
    "pyrift>=0.9.3",
    "pytest>=7",
    "ruff",
    "mypy",
]
```

---

## Publishing to PyPI

```bash
pip install build twine
python -m build
twine upload dist/*
```

Tag your release with a version that matches `PluginManifest.version` and
the `version` field in `pyproject.toml`.

After publishing, users install your plugin with:

```bash
pip install pyrift-myplugin
```

No configuration required — PyRift discovers it via entry points on the next
`pyrift scan` run.

---

## See also

- [`docs/plugins.md`](plugins.md) — quick-reference card
- [`docs/api-stability.md`](api-stability.md) — which symbols are semver-stable
- [`pyrift/base_rule.py`](../pyrift/base_rule.py) — `BaseRule` source
- [`pyrift/finding.py`](../pyrift/finding.py) — `Finding` and `Severity` source
- [`pyrift/testing.py`](../pyrift/testing.py) — testing helpers source