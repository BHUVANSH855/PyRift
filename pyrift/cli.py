"""
pyrift.cli
~~~~~~~~~~
Command-line interface.

    pyrift scan .
    pyrift scan ./myproject --format json
    pyrift scan ./myproject --format markdown
    pyrift baseline create
    pyrift baseline create ./myproject
    pyrift --version
"""
from __future__ import annotations

import argparse
import inspect
import sys
from pathlib import Path

from . import __version__
from .baseline import (
    DEFAULT_BASELINE_FILE,
    BaselineError,
    create_baseline,
    filter_baseline_findings,
    load_baseline,
)
from .finding import Runtime
from .git import GitError, changed_python_files
from .reporter import to_json, to_markdown, to_sarif, to_text
from .scanner import ALL_RULES, BaseRule, ScanResult, scan
from .targets import PythonVersion, TargetConfig, load_pyrift_config


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyrift",
        description=(
            "pyrift — detect silent Python behaviour differences "
            "across CPython versions and CPython vs PyPy."
        ),
    )
    parser.add_argument(
        "--version",
        "-V",
        action="version",
        version=f"pyrift {__version__}",
    )

    sub = parser.add_subparsers(dest="command")

    scan_cmd = sub.add_parser(
        "scan",
        help="Scan a file or directory",
    )
    scan_cmd.add_argument(
        "paths",
        nargs="*",
        default=None,
        help="File or directory paths to scan (default: current directory)",
    )
    scan_cmd.add_argument(
        "--format",
        "-f",
        choices=["text", "json", "markdown", "sarif", "github"],
        default="text",
        help="Output format (default: text)",
    )
    scan_cmd.add_argument(
        "--output",
        "-o",
        default=None,
        help="Write output to a file instead of stdout",
    )
    scan_cmd.add_argument(
        "--exit-zero",
        action="store_true",
        help="Always exit 0 even when findings are found",
    )
    scan_cmd.add_argument(
        "--fail-on-findings",
        action="store_true",
        help="Exit 1 when compatibility findings are found",
    )
    scan_cmd.add_argument(
        "--python-min",
        default=None,
        help=(
            "Minimum supported CPython version, for example 3.10. "
            "Overrides project.requires-python."
        ),
    )
    scan_cmd.add_argument(
        "--python-max",
        default=None,
        help=(
            "Maximum supported CPython version, for example 3.13. "
            "Overrides project.requires-python."
        ),
    )
    scan_cmd.add_argument(
        "--platform",
        choices=["windows", "linux", "macos", "posix"],
        default=None,
        help=(
            "Target platform for compatibility analysis. "
            "Use 'windows', 'linux', 'macos', or 'posix'."
        ),
    )
    scan_cmd.add_argument(
        "--runtime",
        choices=["cpython", "pypy", "both"],
        default=None,
        help=(
            "Target runtime for compatibility analysis. "
            "Use 'cpython', 'pypy', or 'both'. "
            "Default: both."
        ),
    )
    scan_cmd.add_argument(
        "--no-project-config",
        action="store_true",
        help=(
            "Ignore project.requires-python from pyproject.toml."
        ),
    )
    scan_cmd.add_argument(
        "--no-baseline",
        action="store_true",
        help=(
            "Ignore .pyrift-baseline.json when scanning."
        ),
    )

    scan_cmd.add_argument(
        "--only-documented",
        action="store_true",
        default=False,
        help=(
            "Show only findings backed by a documented or deprecated "
            "intent basis — i.e. changes that CPython announced via a "
            "PEP, official docs, or an explicit deprecation path. "
            "Useful when evaluating how a codebase is affected by "
            "intentional, documented CPython behavior changes."
        ),
    )

    scan_cmd.add_argument(
        "--changed-only",
        action="store_true",
        help=(
            "Scan only Python files changed relative to the Git base "
            "revision."
        ),
    )

    scan_cmd.add_argument(
        "--new",
        action="store_true",
        dest="new_only",
        help=(
            "PR mode: require a baseline and show only NEW findings "
            "not present in the baseline."
        ),
    )

    scan_cmd.add_argument(
        "--new-from-base",
        action="store_true",
        help=(
            "PR mode: compare changed-file findings with the Git base "
            "revision and show only NEW findings."
        ),
    )

    scan_cmd.add_argument(
        "--base",
        default="HEAD",
        help=(
            "Git revision used as the comparison base for "
            "--changed-only (default: HEAD)."
        ),
    )

    scan_cmd.add_argument(
        "--select",
        default=None,
        help=(
            "Comma-separated list of rule IDs to run, e.g. "
            "'CPY038,CPY067'. All other rules are skipped. "
            "Cannot be combined with --ignore."
        ),
    )
    scan_cmd.add_argument(
        "--ignore",
        default=None,
        help=(
            "Comma-separated list of rule IDs to skip, e.g. "
            "'PPY014,PPY027'. All other rules still run. "
            "Cannot be combined with --select."
        ),
    )

    baseline_cmd = sub.add_parser(
        "baseline",
        help="Manage the compatibility finding baseline",
    )

    baseline_sub = baseline_cmd.add_subparsers(
        dest="baseline_command",
    )

    baseline_create_cmd = baseline_sub.add_parser(
        "create",
        help="Create a baseline from the current scan",
    )
    baseline_create_cmd.add_argument(
        "path",
        nargs="?",
        default=".",
        help="File or directory to scan (default: current directory)",
    )
    baseline_create_cmd.add_argument(
        "--output",
        "-o",
        default=DEFAULT_BASELINE_FILE,
        help=(
            "Baseline file to create "
            f"(default: {DEFAULT_BASELINE_FILE})"
        ),
    )
    baseline_create_cmd.add_argument(
        "--python-min",
        default=None,
        help=(
            "Minimum supported CPython version, for example 3.10. "
            "Overrides project.requires-python."
        ),
    )
    baseline_create_cmd.add_argument(
        "--python-max",
        default=None,
        help=(
            "Maximum supported CPython version, for example 3.13. "
            "Overrides project.requires-python."
        ),
    )
    baseline_create_cmd.add_argument(
        "--no-project-config",
        action="store_true",
        help=(
            "Ignore project.requires-python from pyproject.toml."
        ),
    )

    explain_cmd = sub.add_parser(
        "explain",
        help="Explain a rule by its ID (e.g. CPY055)",
    )
    explain_cmd.add_argument(
        "rule_id",
        help="Rule ID to explain (e.g. CPY055)",
    )

    sub.add_parser(
        "list-plugins",
        help="List installed PyRift plugins",
    )

    return parser


def _build_target_config(
    args: argparse.Namespace,
) -> TargetConfig | None:
    """Build and validate an optional Python target configuration."""
    if (
        args.python_min is None
        and args.python_max is None
        and getattr(args, "runtime", None) is None
        and getattr(args, "platform", None) is None
    ):
        return None

    try:
        target_config = TargetConfig(
            minimum=(
                PythonVersion.parse(args.python_min)
                if args.python_min is not None
                else None
            ),
            maximum=(
                PythonVersion.parse(args.python_max)
                if args.python_max is not None
                else None
            ),
            runtime=(
                Runtime(args.runtime)
                if getattr(args, "runtime", None) is not None
                else None
            ),
            platform=getattr(args, "platform", None),
        )
    except ValueError as exc:
        print(
            f"pyrift: invalid Python version: {exc}",
            file=sys.stderr,
        )
        sys.exit(2)

    if (
        target_config.minimum is not None
        and target_config.maximum is not None
        and target_config.minimum > target_config.maximum
    ):
        print(
            "pyrift: --python-min cannot be greater than "
            "--python-max",
            file=sys.stderr,
        )
        sys.exit(2)

    return target_config


def _format_result(
    result: ScanResult,
    output_format: str,
) -> str:
    """Format a scan result using the requested output format."""
    if output_format == "json":
        return to_json(result)

    if output_format == "markdown":
        return to_markdown(result)

    if output_format == "sarif":
        return to_sarif(result)

    if output_format == "github":
        from .formatters.github import to_github_annotations
        return to_github_annotations(result)

    return to_text(result)

def _resolve_selected_rules(
    args: argparse.Namespace,
    path: Path | None = None,
) -> list[BaseRule] | None:
    """
    Resolve ``--select``/``--ignore`` into an explicit rule list for
    :func:`pyrift.scanner.scan`, or ``None`` to run every rule (the
    default, unfiltered behavior ``scan()`` already has).

    Precedence (2026-09 audit item #34): explicit CLI flags always win.
    If neither ``--select`` nor ``--ignore`` was passed on the command
    line, fall back to a ``[tool.pyrift]`` table in ``pyproject.toml``
    when one exists, so a project doesn't need to repeat a long CLI
    command line in every CI job.

    Validates rule IDs against the real registry rather than silently
    accepting typos: an unknown ID in either flag is a hard error,
    because a silently-ignored typo would mean "pyrift --select
    CPY0038" (note the extra 0) quietly runs *every* rule instead of
    just one, which is the opposite of what was asked and easy to miss
    in CI output.
    """
    select = getattr(args, "select", None)
    ignore = getattr(args, "ignore", None)

    if not select and not ignore and path is not None and not getattr(
        args, "no_project_config", False
    ):
        try:
            config = load_pyrift_config(path)
        except ValueError as exc:
            print(f"pyrift: invalid [tool.pyrift] config: {exc}", file=sys.stderr)
            sys.exit(2)

        if config is not None:
            if config.select:
                select = ",".join(config.select)
            elif config.ignore:
                ignore = ",".join(config.ignore)

    if not select and not ignore:
        return None

    if select and ignore:
        print(
            "pyrift: --select and --ignore cannot be combined",
            file=sys.stderr,
        )
        sys.exit(2)

    known_ids = {rule.rule_id for rule in ALL_RULES}

    def _parse_ids(raw: str) -> list[str]:
        return [part.strip().upper() for part in raw.split(",") if part.strip()]

    if select:
        wanted = _parse_ids(select)
        unknown = [rule_id for rule_id in wanted if rule_id not in known_ids]
        if unknown:
            print(
                f"pyrift: unknown rule ID(s) in --select: "
                f"{', '.join(unknown)}",
                file=sys.stderr,
            )
            sys.exit(2)
        wanted_set = set(wanted)
        return [rule for rule in ALL_RULES if rule.rule_id in wanted_set]

    excluded = _parse_ids(ignore) if ignore is not None else []
    unknown = [rule_id for rule_id in excluded if rule_id not in known_ids]
    if unknown:
        print(
            f"pyrift: unknown rule ID(s) in --ignore: "
            f"{', '.join(unknown)}",
            file=sys.stderr,
        )
        sys.exit(2)
    excluded_set = set(excluded)
    return [rule for rule in ALL_RULES if rule.rule_id not in excluded_set]


def _scan_changed_files(
    path: Path,
    args: argparse.Namespace,
    target_config: TargetConfig | None,
) -> tuple[ScanResult, int]:
    """Scan only Git-changed Python files."""
    try:
        changed = changed_python_files(path, args.base)
    except GitError as exc:
        print(f"pyrift: {exc}", file=sys.stderr)
        sys.exit(2)

    selected_rules = _resolve_selected_rules(args, path)

    findings = []
    base_findings = []
    rule_errors = []
    files_scanned = 0

    for changed_file in changed:
        file_result = scan(
            changed_file,
            rules=selected_rules,
            target_config=target_config,
            use_project_config=not args.no_project_config,
        )
        findings.extend(file_result.findings)
        rule_errors.extend(file_result.rule_errors)
        files_scanned += file_result.files_scanned

        if getattr(args, "new_from_base", False):
            try:
                from .scanner import _scan_source_at_revision

                base_file_findings, base_file_errors, _ = (
                    _scan_source_at_revision(
                        changed_file,
                        args.base,
                        path,
                        rules=selected_rules,
                        target_config=target_config,
                    )
                )
            except (GitError, RuntimeError) as exc:
                print(
                    f"pyrift: unable to scan base revision: {exc}",
                    file=sys.stderr,
                )
                sys.exit(2)

            base_findings.extend(base_file_findings)
            rule_errors.extend(base_file_errors)

    if getattr(args, "new_from_base", False):
        from .fingerprint import filter_new_findings

        findings = filter_new_findings(
            findings,
            base_findings,
            root=str(path),
        )

    result = ScanResult(
        findings,
        files_scanned,
        rule_errors=rule_errors,
    )

    return result, len(changed)


def _scan_paths(
    paths: list[Path],
    args: argparse.Namespace,
    target_config: TargetConfig | None,
) -> ScanResult:
    """Scan multiple explicitly supplied files or directories."""
    findings = []
    rule_errors = []
    files_scanned = 0
    guard_suppressed = 0

    # Resolve the rule set once from the first (or only) path so a
    # multi-path invocation (``pyrift scan src tests``) always uses a
    # single consistent rule configuration rather than potentially
    # loading a different ``[tool.pyrift]`` table from each directory.
    selected_rules = _resolve_selected_rules(args, paths[0] if paths else None)

    for path in paths:
        result = scan(
            path,
            rules=selected_rules,
            target_config=target_config,
            use_project_config=not args.no_project_config,
        )

        findings.extend(result.findings)
        rule_errors.extend(result.rule_errors)
        files_scanned += result.files_scanned
        guard_suppressed += result.guard_suppressed

    findings.sort(
        key=lambda finding: (
            finding.file.replace("\\", "/").casefold(),
            finding.line,
            finding.col,
            finding.rule_id,
            finding.title,
        )
    )
    rule_errors.sort()

    import os as _os
    scan_base = (
        Path(_os.path.commonpath([str(p) for p in paths]))
        if len(paths) > 1
        else paths[0]
    )

    return ScanResult(
        findings,
        files_scanned,
        rule_errors=rule_errors,
        guard_suppressed=guard_suppressed,
        base_path=scan_base,
    )


def _apply_baseline(
    result: ScanResult,
    path: Path,
    args: argparse.Namespace,
) -> ScanResult:
    """Apply baseline or --new filtering to a scan result."""
    if getattr(args, "new_only", False):
        baseline_path = Path(DEFAULT_BASELINE_FILE)

        if not baseline_path.exists():
            print(
                f"pyrift: --new requires a baseline file "
                f"({DEFAULT_BASELINE_FILE}). Run "
                f"'pyrift baseline create' first.",
                file=sys.stderr,
            )
            sys.exit(2)

        try:
            baseline = load_baseline(baseline_path)
        except BaselineError as exc:
            print(
                f"pyrift: invalid baseline: {exc}",
                file=sys.stderr,
            )
            sys.exit(2)

        new_findings, baseline_findings = filter_baseline_findings(
            result.findings,
            baseline,
            root=str(path),
        )

        return ScanResult(
            new_findings,
            result.files_scanned,
            baseline_suppressed=len(baseline_findings),
            rule_errors=result.rule_errors,
        )

    if args.no_baseline:
        return result

    baseline_path = Path(DEFAULT_BASELINE_FILE)

    if not baseline_path.exists():
        return result

    try:
        baseline = load_baseline(baseline_path)
    except BaselineError as exc:
        print(
            f"pyrift: invalid baseline: {exc}",
            file=sys.stderr,
        )
        sys.exit(2)

    new_findings, baseline_findings = filter_baseline_findings(
        result.findings,
        baseline,
        root=str(path),
    )

    return ScanResult(
        new_findings,
        result.files_scanned,
        baseline_suppressed=len(baseline_findings),
        rule_errors=result.rule_errors,
    )


def _write_output(
    output: str,
    output_path: str | None,
) -> None:
    """Write formatted output to a file or stdout."""
    if output_path:
        try:
            Path(output_path).write_text(
                output,
                encoding="utf-8",
            )
        except OSError as exc:
            print(
                f"pyrift: unable to write output: {exc}",
                file=sys.stderr,
            )
            sys.exit(2)
    else:
        print(output)


def _run_baseline_create(args: argparse.Namespace) -> None:
    """Handle ``pyrift baseline create``."""
    path = Path(args.path).resolve()

    if not path.exists():
        print(
            f"pyrift: path not found: {path}",
            file=sys.stderr,
        )
        sys.exit(2)

    target_config = _build_target_config(args)

    result = scan(
        path,
        target_config=target_config,
        use_project_config=not args.no_project_config,
    )

    try:
        create_baseline(
            result.findings,
            args.output,
            root=str(path),
        )
    except OSError as exc:
        print(
            f"pyrift: unable to create baseline: {exc}",
            file=sys.stderr,
        )
        sys.exit(2)

    print(
        f"Created baseline with {len(result.findings)} "
        f"finding(s): {args.output}"
    )
    sys.exit(0)


def _run_scan(args: argparse.Namespace) -> None:
    """Handle ``pyrift scan``."""
    raw_paths = args.paths or ["."]

    paths = [Path(raw_path).resolve() for raw_path in raw_paths]

    for path in paths:
        if not path.exists():
            print(
                f"pyrift: path not found: {path}",
                file=sys.stderr,
            )
            sys.exit(2)

    # Apply [tool.pyrift] settings beyond select/ignore (which
    # _resolve_selected_rules handles) — format, fail_on_findings,
    # only_documented.  CLI flags always win; config is applied only when
    # the flag is at its default value.
    # NOTE: load_pyrift_config is also called inside _resolve_selected_rules
    # for select/ignore. This second read is accepted as a minor cost (the
    # file is small); the per-path loop in _scan_paths has been fixed to
    # call it once instead of once per directory.
    if not getattr(args, "no_project_config", False):
        try:
            _file_cfg = load_pyrift_config(paths[0])
        except (ValueError, OSError):
            _file_cfg = None
        if _file_cfg is not None:
            if _file_cfg.fail_on_findings:
                args.fail_on_findings = True
            if _file_cfg.only_documented:
                args.only_documented = True
            if _file_cfg.format and args.format == "text":
                args.format = _file_cfg.format

    target_config = _build_target_config(args)
    changed_count: int | None = None

    if args.changed_only:
        if len(paths) != 1:
            print(
                "pyrift: --changed-only accepts exactly one path",
                file=sys.stderr,
            )
            sys.exit(2)

        path = paths[0]
        result, changed_count = _scan_changed_files(
            path,
            args,
            target_config,
        )
    else:
        result = _scan_paths(
            paths,
            args,
            target_config,
        )

    # Baseline filtering root: use the common ancestor of all supplied paths
    # so that multi-path scans (``pyrift scan src tests``) normalise finding
    # paths consistently regardless of which input directory produced them.
    # For a single path the common ancestor is simply that path itself.
    if len(paths) > 1:
        import os as _os
        _baseline_root = Path(_os.path.commonpath([str(p) for p in paths]))
    else:
        _baseline_root = paths[0]
    result = _apply_baseline(result, _baseline_root, args)

    # --only-documented: keep findings where intent is documented or
    # follows an explicit deprecation path.
    if getattr(args, "only_documented", False):
        from .scanner import ScanResult as _SR

        kept = [f for f in result.findings if f.is_documented_change]
        result = _SR(
            kept,
            result.files_scanned,
            baseline_suppressed=result.baseline_suppressed,
            rule_errors=result.rule_errors,
            guard_suppressed=result.guard_suppressed,
        )

    output = _format_result(result, args.format)

    if args.changed_only and args.format == "text":
        summary_lines = [
            "PyRift changed-only scan",
            f"Base: {args.base}",
            f"Changed Python files: {changed_count}",
            f"Files scanned: {result.files_scanned}",
            "",
        ]
        output = "\n".join(summary_lines) + output

    _write_output(output, args.output)

    if not args.exit_zero:
        if result.errors or result.rule_errors:
            sys.exit(1)

        if args.fail_on_findings and result.findings:
            sys.exit(1)

    sys.exit(0)


def _run_explain(args: argparse.Namespace) -> None:
    """Handle ``pyrift explain``."""
    rule_id = args.rule_id.upper()

    try:
        from .rule_metadata import RULE_METADATA
    except ImportError:
        RULE_METADATA = {}

    # Tombstoned IDs are intentionally absent from ALL_RULES but carry a
    # RULE_METADATA entry with status == "tombstone" so we can give a
    # useful message rather than the generic "unknown rule ID" error.
    metadata = RULE_METADATA.get(rule_id, {})
    if metadata.get("status") == "tombstone":
        reason = metadata.get("tombstone_reason", "retired")
        print(
            f"pyrift: {rule_id} is a retired rule ID.\n"
            f"Reason: {reason}\n"
            f"This slot is permanently reserved to prevent ID reuse. "
            f"No active rule carries this identifier.",
            file=sys.stderr,
        )
        sys.exit(2)

    rule = next(
        (candidate for candidate in ALL_RULES
         if candidate.rule_id == rule_id),
        None,
    )

    if rule is None:
        # Detect numeric slots that were intentionally never assigned —
        # currently CPY058–CPY061. These are neither active rules nor
        # tombstones in RULE_METADATA; they are gaps in the numbering
        # sequence that were skipped during development.
        import re as _re
        _gap_ranges: list[tuple[str, range]] = [
            ("CPY", range(58, 62)),   # CPY058–CPY061 never assigned
        ]
        is_intentional_gap = False
        for prefix, gap in _gap_ranges:
            m = _re.fullmatch(r"[A-Z]+(\d+)", rule_id)
            if m and rule_id.startswith(prefix) and int(m.group(1)) in gap:
                is_intentional_gap = True
                break

        if is_intentional_gap:
            print(
                f"pyrift: {rule_id} is an intentional gap in the rule numbering.\n"
                f"This numeric slot was never assigned to any rule. "
                f"The ID is permanently reserved to prevent future reuse.\n"
                f"Use 'pyrift explain CPY062' or later for the next active CPython rule.",
                file=sys.stderr,
            )
        else:
            print(
                f"pyrift: unknown rule ID: {rule_id}",
                file=sys.stderr,
            )
        sys.exit(2)

    lines = [
        f"Rule:        {rule_id}",
        f"Title:       {rule.title}",
        f"Runtime:     {rule.runtime}",
        f"Category:    {getattr(rule, 'category', 'compatibility')}",
    ]

    whatsnew_ref = str(metadata.get("whatsnew_ref", ""))
    if whatsnew_ref:
        if "#" in whatsnew_ref:
            ver, anchor = whatsnew_ref.split("#", 1)
            whatsnew_url = f"https://docs.python.org/3/whatsnew/{ver}.html#{anchor}"
        else:
            whatsnew_url = f"https://docs.python.org/3/whatsnew/{whatsnew_ref}.html"
        lines.append(f"What's New:  {whatsnew_url}")

    gh_issue = str(metadata.get("gh_issue", ""))
    if gh_issue:
        if gh_issue.startswith("cpython/issues/"):
            gh_url = f"https://github.com/{gh_issue}"
        else:
            gh_url = f"https://bugs.python.org/issue/{gh_issue.lstrip('bpo-')}"
        lines.append(f"CPython issue: {gh_url}")

    confidence = metadata.get("confidence", "low")
    if hasattr(confidence, "value"):
        confidence = confidence.value
    lines.append(f"Confidence:  {confidence}")

    affected_versions = metadata.get("affected_versions", "")
    if affected_versions:
        lines.append(f"Affected:    Python {affected_versions}")

    evidence_type = metadata.get("evidence_type", "")
    if hasattr(evidence_type, "value"):
        evidence_type = evidence_type.value

    evidence_source = metadata.get("evidence_source", "")
    if hasattr(evidence_source, "value"):
        evidence_source = evidence_source.value

    # Format evidence source for readability:
    # "pep:0667" → "PEP 667",  "official_docs" → "official docs", etc.
    _ev_display = str(evidence_source)
    if isinstance(evidence_source, str) and evidence_source.startswith("pep:"):
        pep_num = evidence_source[4:].lstrip("0") or "0"
        _ev_display = f"PEP {pep_num}"
    elif isinstance(evidence_source, str):
        _ev_display = evidence_source.replace("_", " ")

    lines.append(
        f"Evidence:    {evidence_type} ({_ev_display})"
    )

    intent_basis = metadata.get("intent_basis", "inferred")
    if hasattr(intent_basis, "value"):
        intent_basis = intent_basis.value
    lines.append(f"Intent basis: {intent_basis}")

    # Extract description and suggestion from the rule's docstring
    doc = inspect.getdoc(rule.__class__) or ""
    if doc:
        # First paragraph after the title line
        lines_doc = [l.strip() for l in doc.split("\n") if l.strip()]
        if len(lines_doc) > 1:
            desc_lines = []
            for dl in lines_doc[1:]:
                if dl.startswith(("---", "Detects:")):
                    break
                desc_lines.append(dl)
            if desc_lines:
                lines.append(f"\nDescription:\n  {' '.join(desc_lines)}")

    last_verified = metadata.get("last_verified", "")
    if last_verified:
        lines.append(f"\nLast verified: {last_verified}")

    print("\n".join(lines))
    sys.exit(0)

def _run_list_plugins() -> None:
    """Handle ``pyrift list-plugins``."""
    from .scanner import list_plugins

    plugins = list_plugins()
    if not plugins:
        print("No PyRift plugins installed.")
        return

    print(f"Installed PyRift plugins ({len(plugins)}):\n")
    for p in plugins:
        name = p["name"]
        version = f"  version : {p['version']}" if p["version"] else ""
        runtime = f"  runtime : {p['runtime']}" if p["runtime"] else ""
        desc = f"  desc    : {p['description']}" if p["description"] else ""
        author = f"  author  : {p['author']}" if p["author"] else ""
        url = f"  url     : {p['url']}" if p["url"] else ""
        min_ver = (
            f"  requires: pyrift>={p['min_pyrift_version']}"
            if p["min_pyrift_version"]
            else ""
        )
        lines = [f"• {name}"] + [
            ln for ln in [version, runtime, desc, author, url, min_ver] if ln
        ]
        print("\n".join(lines))
        print()

def main(argv: list[str] | None = None) -> None:
    """Parse arguments and dispatch to the appropriate command."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan" and args.new_from_base and not args.changed_only:
        print(
            "pyrift: --new-from-base requires --changed-only",
            file=sys.stderr,
        )
        sys.exit(2)

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "baseline":
        if args.baseline_command is None:
            parser.print_help()
            sys.exit(0)

        if args.baseline_command == "create":
            _run_baseline_create(args)
            return

    if args.command == "scan":
        _run_scan(args)
        return

    if args.command == "explain":
        _run_explain(args)
        return

    if args.command == "list-plugins":
        _run_list_plugins()
        return


if __name__ == "__main__":
    main()
