"""PyRift — detect silent Python behaviour differences."""

# ---------------------------------------------------------------------------
# Stable public API — semver-guaranteed (see docs/api-stability.md)
# Plugin authors: import from here, not from pyrift.* submodules directly.
# ---------------------------------------------------------------------------
from .base_rule import BaseRule
from .finding import (
    Confidence,
    EvidenceType,
    Finding,
    IntentBasis,
    Runtime,
    Severity,
    runtime_from_str,
)
from .plugin import PluginManifest
from .reporter import to_json
from .scanner import ALL_RULES, ScanResult, scan, scan_source

# ---------------------------------------------------------------------------
# Testing helpers — stable for plugin authors (pyrift.testing)
# ---------------------------------------------------------------------------
from .testing import (
    assert_finding_at,
    assert_no_findings,
    make_target,
    run,
    run_on_file,
)

__version__ = "0.9.2"

__all__ = [  # noqa: RUF022  # section comments prevent auto-sort
    # core — stable
    "ALL_RULES",
    "BaseRule",
    "Confidence",
    "EvidenceType",
    "Finding",
    "IntentBasis",
    "PluginManifest",
    "Runtime",
    "ScanResult",
    "Severity",
    "__version__",
    "runtime_from_str",
    "scan",
    "scan_source",
    "to_json",
    # testing helpers — stable
    "assert_finding_at",
    "assert_no_findings",
    "make_target",
    "run",
    "run_on_file",
]