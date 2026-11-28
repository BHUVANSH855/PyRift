"""PyRift — detect silent Python behaviour differences."""

# ---------------------------------------------------------------------------
# Public rule-authoring API
# Plugin authors: import from here, not from pyrift.* submodules directly.
# Everything listed in __all__ is stable public API.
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

# ---------------------------------------------------------------------------
# Public testing API
# Import these in your plugin test suite.
# ---------------------------------------------------------------------------
from .plugin import PluginManifest
from .reporter import to_json
from .scanner import ALL_RULES, ScanResult, scan, scan_source
from .testing import (
    assert_finding_at,
    assert_no_findings,
    make_target,
    run,
    run_on_file,
)

__version__ = "0.9.2"

__all__ = [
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
    "assert_finding_at",
    "assert_no_findings",
    "make_target",
    "run",
    "run_on_file",
    "runtime_from_str",
    "scan",
    "scan_source",
    "to_json",
]