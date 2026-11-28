"""Tests for pyrift.testing — the public plugin testing utilities."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import pytest

import pyrift
from pyrift.base_rule import BaseRule
from pyrift.finding import Finding, Severity
from pyrift.testing import (
    assert_finding_at,
    assert_no_findings,
    make_target,
    run,
    run_on_file,
)

# ---------------------------------------------------------------------------
# Minimal rules used by tests
# ---------------------------------------------------------------------------


class _AlwaysFiringRule(BaseRule):
    """Fires on every module node — useful to test that run() works."""

    rule_id = "TST001"
    title = "Always fires"
    runtime = "both"
    severity = Severity.WARNING

    def check(
        self,
        node: ast.AST,
        filename: str,
        target_config: Any = None,
    ) -> list[Finding]:
        return [
            Finding(
                file=filename,
                line=1,
                col=0,
                rule_id=self.rule_id,
                title=self.title,
                severity=self.severity,
            )
        ]


class _NeverFiringRule(BaseRule):
    """Never fires — useful to test assert_no_findings."""

    rule_id = "TST002"
    title = "Never fires"
    runtime = "both"
    severity = Severity.WARNING

    def check(
        self,
        node: ast.AST,
        filename: str,
        target_config: Any = None,
    ) -> list[Finding]:
        return []


class _LineAwareRule(BaseRule):
    """Fires on every ast.Import node, reporting its actual line number."""

    rule_id = "TST003"
    title = "Import detected"
    runtime = "both"
    severity = Severity.WARNING

    def check(
        self,
        node: ast.AST,
        filename: str,
        target_config: Any = None,
    ) -> list[Finding]:
        findings = []
        for n in ast.walk(node):
            if isinstance(n, ast.Import):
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


# ---------------------------------------------------------------------------
# Tests for run()
# ---------------------------------------------------------------------------


class TestRun:
    def test_returns_list(self):
        rule = _AlwaysFiringRule()
        result = run(rule, "x = 1")
        assert isinstance(result, list)

    def test_firing_rule_returns_findings(self):
        rule = _AlwaysFiringRule()
        result = run(rule, "x = 1")
        assert len(result) == 1
        assert isinstance(result[0], Finding)

    def test_silent_rule_returns_empty_list(self):
        rule = _NeverFiringRule()
        result = run(rule, "x = 1")
        assert result == []

    def test_source_is_dedented(self):
        """Indented triple-quoted source strings must work correctly."""
        rule = _LineAwareRule()
        result = run(rule, """
            import os
            import sys
        """)
        assert len(result) == 2

    def test_default_filename_is_test(self):
        rule = _AlwaysFiringRule()
        result = run(rule, "x = 1")
        assert result[0].file == "<test>"

    def test_custom_filename_is_used(self):
        rule = _AlwaysFiringRule()
        result = run(rule, "x = 1", filename="myfile.py")
        assert result[0].file == "myfile.py"

    def test_target_config_is_passed(self):
        """run() must forward target_config to rule.check()."""

        class _TargetAwareRule(BaseRule):
            rule_id = "TST004"
            title = "Target aware"
            runtime = "cpython"
            severity = Severity.WARNING
            received_target = None

            def check(self, node, filename, target_config=None):
                _TargetAwareRule.received_target = target_config
                return []

        rule = _TargetAwareRule()
        cfg = make_target(python_min="3.10")
        run(rule, "x = 1", target_config=cfg)
        assert _TargetAwareRule.received_target is cfg

    def test_invalid_source_raises_syntax_error(self):
        rule = _NeverFiringRule()
        with pytest.raises(SyntaxError):
            run(rule, "def (broken")


# ---------------------------------------------------------------------------
# Tests for run_on_file()
# ---------------------------------------------------------------------------


class TestRunOnFile:
    def test_reads_file_and_returns_findings(self, tmp_path: Path):
        py_file = tmp_path / "sample.py"
        py_file.write_text("import os\n", encoding="utf-8")

        rule = _LineAwareRule()
        result = run_on_file(rule, py_file)
        assert len(result) == 1
        assert result[0].line == 1

    def test_filename_in_finding_is_file_path(self, tmp_path: Path):
        py_file = tmp_path / "sample.py"
        py_file.write_text("import os\n", encoding="utf-8")

        rule = _LineAwareRule()
        result = run_on_file(rule, py_file)
        assert str(py_file) in result[0].file

    def test_accepts_string_path(self, tmp_path: Path):
        py_file = tmp_path / "sample.py"
        py_file.write_text("import os\n", encoding="utf-8")

        rule = _LineAwareRule()
        result = run_on_file(rule, str(py_file))
        assert len(result) == 1

    def test_missing_file_raises(self):
        rule = _NeverFiringRule()
        with pytest.raises(FileNotFoundError):
            run_on_file(rule, "/nonexistent/path/file.py")

    def test_target_config_forwarded(self, tmp_path: Path):
        py_file = tmp_path / "sample.py"
        py_file.write_text("x = 1\n", encoding="utf-8")

        cfg = make_target(runtime="graalpy")
        rule = _NeverFiringRule()
        result = run_on_file(rule, py_file, target_config=cfg)
        assert result == []


# ---------------------------------------------------------------------------
# Tests for assert_no_findings()
# ---------------------------------------------------------------------------


class TestAssertNoFindings:
    def test_passes_on_empty_list(self):
        assert_no_findings([])  # must not raise

    def test_raises_on_non_empty(self):
        rule = _AlwaysFiringRule()
        findings = run(rule, "x = 1")
        with pytest.raises(AssertionError) as exc_info:
            assert_no_findings(findings)
        assert "TST001" in str(exc_info.value)
        assert "1" in str(exc_info.value)

    def test_custom_msg_included_in_error(self):
        rule = _AlwaysFiringRule()
        findings = run(rule, "x = 1")
        with pytest.raises(AssertionError) as exc_info:
            assert_no_findings(findings, msg="oops")
        assert "oops" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Tests for assert_finding_at()
# ---------------------------------------------------------------------------


class TestAssertFindingAt:
    def setup_method(self):
        rule = _LineAwareRule()
        self.findings = run(rule, "import os\nimport sys\n")

    def test_returns_finding_on_match(self):
        f = assert_finding_at(self.findings, line=1)
        assert isinstance(f, Finding)

    def test_matches_correct_line(self):
        f = assert_finding_at(self.findings, line=2)
        assert f.line == 2

    def test_raises_when_line_not_found(self):
        with pytest.raises(AssertionError) as exc_info:
            assert_finding_at(self.findings, line=99)
        assert "line=99" in str(exc_info.value)

    def test_col_filter_matches(self):
        f = assert_finding_at(self.findings, line=1, col=0)
        assert f.col == 0

    def test_col_filter_raises_when_wrong(self):
        with pytest.raises(AssertionError):
            assert_finding_at(self.findings, line=1, col=99)

    def test_rule_id_filter_matches(self):
        f = assert_finding_at(self.findings, line=1, rule_id="TST003")
        assert f.rule_id == "TST003"

    def test_rule_id_filter_excludes_others(self):
        with pytest.raises(AssertionError):
            assert_finding_at(self.findings, line=1, rule_id="NOMATCH")

    def test_severity_filter_matches(self):
        f = assert_finding_at(self.findings, line=1, severity=Severity.WARNING)
        assert f.severity == Severity.WARNING

    def test_severity_filter_excludes(self):
        with pytest.raises(AssertionError):
            assert_finding_at(self.findings, line=1, severity=Severity.ERROR)

    def test_custom_msg_in_error(self):
        with pytest.raises(AssertionError) as exc_info:
            assert_finding_at(self.findings, line=99, msg="context note")
        assert "context note" in str(exc_info.value)

    def test_all_findings_listed_in_error(self):
        with pytest.raises(AssertionError) as exc_info:
            assert_finding_at(self.findings, line=99)
        assert "TST003" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Tests for make_target()
# ---------------------------------------------------------------------------


class TestMakeTarget:
    def test_returns_target_config(self):
        from pyrift.targets import TargetConfig
        cfg = make_target()
        assert isinstance(cfg, TargetConfig)

    def test_no_args_gives_unconstrained_target(self):
        cfg = make_target()
        assert cfg.minimum is None
        assert cfg.maximum is None
        assert cfg.runtime is None

    def test_python_min_parsed(self):
        cfg = make_target(python_min="3.10")
        assert cfg.minimum is not None
        assert cfg.minimum.major == 3
        assert cfg.minimum.minor == 10

    def test_python_max_parsed(self):
        cfg = make_target(python_max="3.13")
        assert cfg.maximum is not None
        assert cfg.maximum.major == 3
        assert cfg.maximum.minor == 13

    def test_builtin_runtime_parsed_to_enum(self):
        from pyrift.finding import Runtime
        cfg = make_target(runtime="cpython")
        assert cfg.runtime is Runtime.CPYTHON

    def test_plugin_runtime_kept_as_string(self):
        cfg = make_target(runtime="graalpy")
        assert cfg.runtime == "graalpy"

    def test_make_target_works_with_run(self):
        cfg = make_target(python_min="3.10", runtime="cpython")
        rule = _NeverFiringRule()
        result = run(rule, "x = 1", target_config=cfg)
        assert result == []


# ---------------------------------------------------------------------------
# Tests for public API exports
# ---------------------------------------------------------------------------


class TestPublicAPIExports:
    def test_run_exported_from_pyrift(self):
        assert hasattr(pyrift, "run")
        assert "run" in pyrift.__all__

    def test_run_on_file_exported_from_pyrift(self):
        assert hasattr(pyrift, "run_on_file")
        assert "run_on_file" in pyrift.__all__

    def test_assert_no_findings_exported(self):
        assert hasattr(pyrift, "assert_no_findings")
        assert "assert_no_findings" in pyrift.__all__

    def test_assert_finding_at_exported(self):
        assert hasattr(pyrift, "assert_finding_at")
        assert "assert_finding_at" in pyrift.__all__

    def test_make_target_exported(self):
        assert hasattr(pyrift, "make_target")
        assert "make_target" in pyrift.__all__

    def test_importable_directly_from_pyrift_testing(self):
        """Plugin authors can import from pyrift.testing directly."""
        from pyrift.testing import (  # noqa: F401
            assert_finding_at,
            assert_no_findings,
            make_target,
            run,
            run_on_file,
        )