"""
pyrift.testing
~~~~~~~~~~~~~~
Public testing utilities for PyRift plugin authors.

Import these in your plugin's test suite instead of copying internals::

    from pyrift.testing import run, assert_no_findings, assert_finding_at

These helpers are part of PyRift's stable public API.  Plugin authors can
rely on them remaining importable and behaving consistently across PyRift
releases that do not bump the major version.

Typical usage::

    from pyrift.testing import run, assert_no_findings, assert_finding_at
    from pyrift_myplugin.rules import MyRule

    rule = MyRule()

    def test_fires_on_bad_code():
        findings = run(rule, "bad_call()")
        assert len(findings) == 1
        assert_finding_at(findings, line=1)

    def test_clean_code_is_silent():
        assert_no_findings(run(rule, "good_call()"))
"""
from __future__ import annotations

import ast
import textwrap
from pathlib import Path

from .base_rule import BaseRule
from .finding import Finding, Severity
from .targets import TargetConfig

__all__ = [
    "assert_finding_at",
    "assert_no_findings",
    "make_target",
    "run",
    "run_on_file",
]


def run(
    rule: BaseRule,
    source: str,
    filename: str = "<test>",
    target_config: TargetConfig | None = None,
) -> list[Finding]:
    """Run *rule* against *source* and return all findings.

    *source* is dedented automatically, so you can use indented triple-quoted
    strings in your tests without worrying about leading whitespace::

        findings = run(rule, '''
            import distutils
        ''')
    """
    tree = ast.parse(textwrap.dedent(source))
    return rule.check(tree, filename, target_config)


def run_on_file(
    rule: BaseRule,
    path: str | Path,
    target_config: TargetConfig | None = None,
) -> list[Finding]:
    """Run *rule* against an actual file on disk and return all findings."""
    p = Path(path)
    source = p.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(p))
    return rule.check(tree, str(p), target_config)


def assert_no_findings(
    findings: list[Finding],
    *,
    msg: str = "",
) -> None:
    """Assert that *findings* is empty."""
    if findings:
        lines = [f"  [{f.severity.value.upper()}] {f.rule_id} at line {f.line}: {f.title}" for f in findings]
        prefix = f"{msg}\n" if msg else ""
        raise AssertionError(
            f"{prefix}Expected no findings but got {len(findings)}:\n"
            + "\n".join(lines)
        )


def assert_finding_at(
    findings: list[Finding],
    *,
    line: int,
    col: int | None = None,
    rule_id: str | None = None,
    severity: Severity | None = None,
    msg: str = "",
) -> Finding:
    """Assert that *findings* contains at least one finding at *line*."""
    candidates = findings
    if rule_id is not None:
        candidates = [f for f in candidates if f.rule_id == rule_id]
    if severity is not None:
        candidates = [f for f in candidates if f.severity == severity]

    matched = [f for f in candidates if f.line == line]
    if col is not None:
        matched = [f for f in matched if f.col == col]

    if not matched:
        prefix = f"{msg}\n" if msg else ""
        all_lines = [
            f"  [{f.rule_id}] line {f.line}, col {f.col}"
            for f in findings
        ]
        location = f"line={line}" + (f", col={col}" if col is not None else "")
        raise AssertionError(
            f"{prefix}No finding at {location}"
            + (f" for rule_id={rule_id!r}" if rule_id else "")
            + ".\nAll findings:\n"
            + ("\n".join(all_lines) if all_lines else "  (none)")
        )

    return matched[0]


def make_target(
    *,
    python_min: str | None = None,
    python_max: str | None = None,
    runtime: str | None = None,
) -> TargetConfig:
    """Build a TargetConfig for use in tests."""
    from .finding import runtime_from_str
    from .targets import PythonVersion

    py_min = PythonVersion.parse(python_min) if python_min else None
    py_max = PythonVersion.parse(python_max) if python_max else None
    rt = runtime_from_str(runtime) if runtime else None

    return TargetConfig(
        minimum=py_min,
        maximum=py_max,
        runtime=rt,
    )