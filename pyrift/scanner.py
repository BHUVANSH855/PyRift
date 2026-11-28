"""
pyrift.scanner
~~~~~~~~~~~~~~
Core scanning engine.
Parses Python files into ASTs and runs all registered rules.
"""
from __future__ import annotations

import ast
import logging
import os
import re
from collections.abc import Iterator
from pathlib import Path

from .analysis.guards import build_guard_index, guard_reduces_risk
from .base_rule import BaseRule
from .finding import Confidence, Finding, RuleCategory, Runtime, Severity

# All rules accept target_config (default=None). No per-rule introspection needed.
from .rules.cpython.cpy001_dict_ordering import DictOrderingRule
from .rules.cpython.cpy002_exception_notes import ExceptionNotesRule
from .rules.cpython.cpy003_union_type_syntax import UnionTypeSyntaxRule
from .rules.cpython.cpy004_tomllib import TomllibRule
from .rules.cpython.cpy005_match_case import MatchCaseRule
from .rules.cpython.cpy006_asyncio_timeout import AsyncioTimeoutRule
from .rules.cpython.cpy007_removed_modules import RemovedModulesRule
from .rules.cpython.cpy008_slots_dict import SlotsDictRule
from .rules.cpython.cpy009_exception_group import ExceptionGroupRule
from .rules.cpython.cpy010_dataclass_slots import DataclassSlotsRule
from .rules.cpython.cpy011_typing_self import TypingSelfRule
from .rules.cpython.cpy012_literal_string import LiteralStringRule
from .rules.cpython.cpy013_override import OverrideRule
from .rules.cpython.cpy014_type_alias import TypeAliasRule
from .rules.cpython.cpy015_never import NeverRule
from .rules.cpython.cpy016_typevartuple import TypeVarTupleRule
from .rules.cpython.cpy017_unpack import UnpackRule
from .rules.cpython.cpy018_required import RequiredRule
from .rules.cpython.cpy019_distutils import DistutilsRule
from .rules.cpython.cpy020_datetime_utc import DatetimeUTCRule
from .rules.cpython.cpy022_bool_inversion import BoolInversionRule
from .rules.cpython.cpy023_multiprocessing_fork import MultiprocessingForkRule
from .rules.cpython.cpy024_typeguard import TypeGuardRule
from .rules.cpython.cpy025_paramspec import ParamSpecRule
from .rules.cpython.cpy026_typing_io_re import TypingIoReRule
from .rules.cpython.cpy027_locale_resetlocale import LocaleResetlocaleRule
from .rules.cpython.cpy028_lib2to3 import Lib2to3Rule
from .rules.cpython.cpy029_locals_behaviour import LocalsBehaviourRule
from .rules.cpython.cpy030_sys_path_bytes import SysPathBytesRule
from .rules.cpython.cpy031_assert_never import AssertNeverRule
from .rules.cpython.cpy032_reveal_type import RevealTypeRule
from .rules.cpython.cpy033_is_relative_to import IsRelativeToRule
from .rules.cpython.cpy034_bit_count import BitCountRule
from .rules.cpython.cpy035_removeprefix import RemovePrefixRule
from .rules.cpython.cpy036_datetime_utcnow import DatetimeUtcnowRule
from .rules.cpython.cpy037_datetime_utcfromtimestamp import DatetimeUtcfromtimestampRule
from .rules.cpython.cpy038_asyncio_get_event_loop import AsyncioGetEventLoopRule
from .rules.cpython.cpy039_zoneinfo import ZoneInfoRule
from .rules.cpython.cpy040_graphlib import GraphlibRule
from .rules.cpython.cpy041_dict_merge_operator import DictMergeOperatorRule
from .rules.cpython.cpy042_aiter_anext import AiterAnextRule
from .rules.cpython.cpy043_math_lcm import MathLcmRule
from .rules.cpython.cpy044_math_gcd_multi import MathGcdMultiRule
from .rules.cpython.cpy045_nan_hash import NanHashRule
from .rules.cpython.cpy046_open_encoding import OpenEncodingRule
from .rules.cpython.cpy047_bytesstring_removed import ByteStringRemovedRule
from .rules.cpython.cpy048_concurrent_interpreters import ConcurrentInterpretersRule
from .rules.cpython.cpy049_compression_zstd import CompressionZstdRule
from .rules.cpython.cpy050_purepath_is_reserved import PurePathIsReservedRule
from .rules.cpython.cpy051_free_threaded_global_state import FreeThreadedGlobalStateRule
from .rules.cpython.cpy053_typing_get_overloads import TypingGetOverloadsRule
from .rules.cpython.cpy054_int_trunc import IntTruncRule
from .rules.cpython.cpy055_notimplemented_bool import NotImplementedBoolRule
from .rules.cpython.cpy057_pickle_protocol import PickleProtocolRule
from .rules.cpython.cpy062_template_string import TemplateStringRule
from .rules.cpython.cpy063_annotationlib import AnnotationLibRule
from .rules.cpython.cpy064_ast_deprecated_nodes import AstDeprecatedNodesRule
from .rules.cpython.cpy065_pkgutil_find_loader import PkgutilFindLoaderRule
from .rules.cpython.cpy066_asyncio_child_watcher import AsyncioChildWatcherRule
from .rules.cpython.cpy067_typing_namedtuple_keyword import TypingNamedTupleKeywordRule
from .rules.cpython.cpy068_typing_no_type_check_decorator import (
    TypingNoTypeCheckDecoratorRule,
)
from .rules.cpython.cpy069_asyncio_iscoroutinefunction import (
    AsyncioIscoroutinefunctionRule,
)
from .rules.cpython.cpy070_asyncio_event_loop_policy import AsyncioEventLoopPolicyRule
from .rules.cpython.cpy071_pty_master_slave_open import PtyMasterSlaveOpenRule
from .rules.cpython.cpy072_importlib_abc_resource import ImportlibAbcResourceRule
from .rules.cpython.cpy073_sqlite3_version import Sqlite3VersionRemovedRule
from .rules.cpython.cpy074_co_lnotab_deprecated import CoLnotabDeprecatedRule
from .rules.cpython.cpy075_http_server_cgi import HttpServerCGIHandlerRule
from .rules.cpython.cpy076_ssl_wrap_socket import SslWrapSocketRule
from .rules.cpython.cpy077_typing_typeddict_functional import (
    TypingTypedDictFunctionalRule,
)
from .rules.cpython.cpy078_functools_reduce_kwargs import (
    FunctoolsReduceKeywordArgsRule,
)
from .rules.cpython.cpy079_bytestring_deprecated import ByteStringDeprecatedRule
from .rules.cpython.cpy080_shutil_rmtree_onerror import ShutilRmtreeOnErrorRule
from .rules.cpython.cpy081_sys_last_exc import SysLastExcRule
from .rules.cpython.cpy082_tarfile_extraction_filter import TarfileExtractionFilterRule
from .rules.cpython.cpy083_array_u_typecode import ArrayUTypecodeRule
from .rules.cpython.cpy084_urllib_urlopen_deprecated import UrllibUrlopenDeprecatedRule
from .rules.cpython.cpy085_codecs_open import CodecsOpenRule
from .rules.cpython.cpy086_os_popen_spawn import OsPopenSpawnRule
from .rules.cpython.cpy087_ssl_deprecated_protocols import SslDeprecatedProtocolsRule
from .rules.cpython.cpy088_sre_modules_removed import SreModulesRemovedRule
from .rules.cpython.cpy089_platform_java_ver import PlatformJavaVerRule
from .rules.cpython.cpy090_profile_deprecated import ProfileDeprecatedRule
from .rules.cpython.cpy091_generator_throw_args import GeneratorThrowArgsRule
from .rules.cpython.cpy092_logging_warn import LoggingWarnRule
from .rules.cpython.cpy093_glob_removed import GlobRemovedRule
from .rules.cpython.cpy094_abc_deprecated_decorators import AbcDeprecatedDecoratorsRule
from .rules.cpython.cpy095_argparse_boolean_optional_removed import (
    ArgparseBooleanOptionalRemovedRule,
)
from .rules.cpython.cpy096_threading_rlock_args_removed import (
    ThreadingRLockArgsRemovedRule,
)
from .rules.cpython.cpy097_wave_mark_methods_removed import WaveMarkMethodsRemovedRule
from .rules.cpython.cpy098_calendar_deprecated_constants import (
    CalendarDeprecatedConstantsRule,
)
from .rules.pypy.ppy001_gc_finalizer import GcFinalizerRule
from .rules.pypy.ppy002_ctypes import CtypesRule
from .rules.pypy.ppy003_getrefcount import GetRefcountRule
from .rules.pypy.ppy004_weakref_proxy import WeakrefProxyRule
from .rules.pypy.ppy005_io_buffering import IoBufferingRule
from .rules.pypy.ppy006_builtin_monkey_patch import BuiltinMonkeyPatchRule
from .rules.pypy.ppy007_sys_intern import SysInternRule
from .rules.pypy.ppy008_threading_local import ThreadingLocalRule
from .rules.pypy.ppy009_id_stability import IdStabilityRule
from .rules.pypy.ppy010_gc_collect import GcCollectRule
from .rules.pypy.ppy011_array import ArrayTypeCodeRule
from .rules.pypy.ppy012_subclassing_builtins import SubclassingBuiltinsRule
from .rules.pypy.ppy013_getsizeof import GetSizeofRule
from .rules.pypy.ppy014_string_concat import StringConcatLoopRule
from .rules.pypy.ppy015_generator_gc import GeneratorGCRule
from .rules.pypy.ppy016_instance_dict_order import InstanceDictOrderRule
from .rules.pypy.ppy017_del_existing_class import DelExistingClassRule
from .rules.pypy.ppy018_recursion_limit import RecursionLimitRule
from .rules.pypy.ppy019_nan_identity import NanIdentityRule
from .rules.pypy.ppy021_socket_gc import SocketGCRule
from .rules.pypy.ppy022_hash_randomisation import HashRandomisationRule
from .rules.pypy.ppy023_inspect_ismethod import InspectIsMethodRule
from .rules.pypy.ppy024_timeit import TimeitRule
from .rules.pypy.ppy025_set_ordering import SetOrderingRule
from .rules.pypy.ppy026_builtins_module import BuiltinsModuleRule
from .rules.pypy.ppy027_module_attr_delete import ModuleAttrDeleteRule
from .rules.pypy.ppy028_readline_parse_bind import ReadlineParseBindRule
from .rules.pypy.ppy029_builtins_assign import BuiltinsAssignRule
from .rules.pypy.ppy030_sys_flags import SysFlagsRule
from .rules.pypy.ppy031_integer_identity import IntegerIdentityRule
from .rules.pypy.ppy032_dict_key_mutation import DictKeyMutationRule
from .rules.pypy.ppy033_del_ignored_exceptions import DelIgnoredExceptionsRule
from .rules.pypy.ppy034_hash_minus_one import HashMinusOneRule
from .rules.pypy.ppy035_c_extensions import CExtensionsRule
from .rules.pypy.ppy036_open_flush import OpenFlushRule
from .rules.pypy.ppy037_os_urandom import OsUrandomRule
from .rules.pypy.ppy038_decimal import DecimalBackendRule
from .rules.pypy.ppy039_os_fork import OsForkRule
from .rules.pypy.ppy040_subprocess_pipe import SubprocessPipeRule
from .rules.pypy.ppy041_dict_merge_pypy import DictMergePypyRule
from .rules.pypy.ppy042_print_flush import PrintFlushRule
from .rules.pypy.ppy044_exception_chaining import ExceptionChainingRule
from .rules.pypy.ppy045_sys_settrace import SysSettraceRule
from .rules.pypy.ppy047_ctypes_find_library import CtypesFindLibraryRule
from .rules.pypy.ppy049_gc_behavior import GcBehaviorRule
from .rules.pypy.ppy051_co_lnotab import CoLnotabPyPyRule
from .rules.pypy.ppy052_importlib_abc import ImportlibAbcPyPyRule
from .rules.pypy.ppy053_lru_cache_thread_safety import LruCacheThreadSafetyRule
from .rules.pypy.ppy054_memoryview_buffer_error import MemoryviewBufferErrorRule
from .rules.pypy.ppy055_sys_setprofile import SysSetprofileRule
from .rules.pypy.ppy056_weakref_slotted import WeakrefSlottedRule
from .rules.pypy.ppy057_copyreg_dispatch_table import CopyregDispatchTableRule
from .rules.pypy.ppy058_type_mro_c_ext import TypeMroCExtRule
from .targets import PerPathConfig, TargetConfig, load_project_targets

logger = logging.getLogger(__name__)

_BUILTIN_RULES: list[BaseRule] = [
    # CPython rules (sorted by rule ID)
    DictOrderingRule(),
    ExceptionNotesRule(),
    UnionTypeSyntaxRule(),
    TomllibRule(),
    MatchCaseRule(),
    AsyncioTimeoutRule(),
    RemovedModulesRule(),
    SlotsDictRule(),
    ExceptionGroupRule(),
    DataclassSlotsRule(),
    TypingSelfRule(),
    LiteralStringRule(),
    OverrideRule(),
    TypeAliasRule(),
    NeverRule(),
    TypeVarTupleRule(),
    UnpackRule(),
    RequiredRule(),
    DistutilsRule(),
    DatetimeUTCRule(),
    BoolInversionRule(),
    MultiprocessingForkRule(),
    TypeGuardRule(),
    ParamSpecRule(),
    TypingIoReRule(),
    LocaleResetlocaleRule(),
    Lib2to3Rule(),
    LocalsBehaviourRule(),
    SysPathBytesRule(),
    AssertNeverRule(),
    RevealTypeRule(),
    IsRelativeToRule(),
    BitCountRule(),
    RemovePrefixRule(),
    DatetimeUtcnowRule(),
    DatetimeUtcfromtimestampRule(),
    AsyncioGetEventLoopRule(),
    ZoneInfoRule(),
    GraphlibRule(),
    DictMergeOperatorRule(),
    AiterAnextRule(),
    MathLcmRule(),
    MathGcdMultiRule(),
    NanHashRule(),
    OpenEncodingRule(),
    ByteStringRemovedRule(),
    ConcurrentInterpretersRule(),
    CompressionZstdRule(),
    PurePathIsReservedRule(),
    FreeThreadedGlobalStateRule(),
    TypingGetOverloadsRule(),
    IntTruncRule(),
    NotImplementedBoolRule(),
    PickleProtocolRule(),
    TemplateStringRule(),
    AnnotationLibRule(),
    AstDeprecatedNodesRule(),
    PkgutilFindLoaderRule(),
    AsyncioChildWatcherRule(),
    TypingNamedTupleKeywordRule(),
    TypingNoTypeCheckDecoratorRule(),
    AsyncioIscoroutinefunctionRule(),
    AsyncioEventLoopPolicyRule(),
    PtyMasterSlaveOpenRule(),
    ImportlibAbcResourceRule(),
    Sqlite3VersionRemovedRule(),
    CoLnotabDeprecatedRule(),
    HttpServerCGIHandlerRule(),
    SslWrapSocketRule(),
    TypingTypedDictFunctionalRule(),
    FunctoolsReduceKeywordArgsRule(),
    ByteStringDeprecatedRule(),
    ShutilRmtreeOnErrorRule(),
    SysLastExcRule(),
    TarfileExtractionFilterRule(),
    ArrayUTypecodeRule(),
    UrllibUrlopenDeprecatedRule(),
    CodecsOpenRule(),
    OsPopenSpawnRule(),
    SslDeprecatedProtocolsRule(),
    SreModulesRemovedRule(),
    PlatformJavaVerRule(),
    ProfileDeprecatedRule(),
    GeneratorThrowArgsRule(),
    LoggingWarnRule(),
    GlobRemovedRule(),
    AbcDeprecatedDecoratorsRule(),
    ArgparseBooleanOptionalRemovedRule(),
    ThreadingRLockArgsRemovedRule(),
    WaveMarkMethodsRemovedRule(),
    CalendarDeprecatedConstantsRule(),
    # PyPy rules (sorted by rule ID)
    GcFinalizerRule(),
    CtypesRule(),
    GetRefcountRule(),
    WeakrefProxyRule(),
    IoBufferingRule(),
    BuiltinMonkeyPatchRule(),
    SysInternRule(),
    ThreadingLocalRule(),
    IdStabilityRule(),
    GcCollectRule(),
    ArrayTypeCodeRule(),
    SubclassingBuiltinsRule(),
    GetSizeofRule(),
    StringConcatLoopRule(),
    GeneratorGCRule(),
    InstanceDictOrderRule(),
    DelExistingClassRule(),
    RecursionLimitRule(),
    NanIdentityRule(),
    SocketGCRule(),
    HashRandomisationRule(),
    InspectIsMethodRule(),
    TimeitRule(),
    SetOrderingRule(),
    BuiltinsModuleRule(),
    ModuleAttrDeleteRule(),
    ReadlineParseBindRule(),
    BuiltinsAssignRule(),
    SysFlagsRule(),
    IntegerIdentityRule(),
    DictKeyMutationRule(),
    DelIgnoredExceptionsRule(),
    HashMinusOneRule(),
    CExtensionsRule(),
    OpenFlushRule(),
    OsUrandomRule(),
    DecimalBackendRule(),
    OsForkRule(),
    SubprocessPipeRule(),
    DictMergePypyRule(),
    PrintFlushRule(),
    ExceptionChainingRule(),
    SysSettraceRule(),
    CtypesFindLibraryRule(),
    GcBehaviorRule(),
    CoLnotabPyPyRule(),
    ImportlibAbcPyPyRule(),
    LruCacheThreadSafetyRule(),
    MemoryviewBufferErrorRule(),
    SysSetprofileRule(),
    WeakrefSlottedRule(),
    CopyregDispatchTableRule(),
    TypeMroCExtRule(),
]


def _load_plugin_rules() -> list[BaseRule]:
    """Discover and load rules from installed pyrift plugins.

    Plugins register rules via the ``pyrift.rules`` entry-point group::

        [project.entry-points."pyrift.rules"]
        myplugin = "myplugin.rules:get_rules"

    The callable must return a list of :class:`~pyrift.base_rule.BaseRule`
    instances.  A plugin that raises or returns invalid objects is skipped
    with a warning so a broken plugin never crashes a scan.

    If a plugin also registers a ``pyrift.manifest`` entry point pointing
    to a :class:`~pyrift.plugin.PluginManifest`, PyRift reads it and
    warns when the plugin requires a newer PyRift than is installed.
    """
    from importlib.metadata import entry_points

    try:
        from importlib.metadata import version as _pkg_version
        __version__ = _pkg_version("pyrift")
    except Exception:  # noqa: BLE001
        __version__ = "0.0.0"

    # Build a name→manifest map from the optional pyrift.manifest group.
    manifest_eps = {ep.name: ep for ep in entry_points(group="pyrift.manifest")}

    plugin_rules: list[BaseRule] = []
    seen_prefixes: dict[str, str] = {}  # prefix → plugin name

    for ep in entry_points(group="pyrift.rules"):
        try:
            # --- optional manifest ---
            if ep.name in manifest_eps:
                try:
                    manifest = manifest_eps[ep.name].load()
                    _check_manifest_version(manifest, ep.name, __version__)
                except Exception as manifest_exc:  # noqa: BLE001
                    logger.warning(
                        "pyrift plugin %r manifest could not be read: %s",
                        ep.name,
                        manifest_exc,
                    )

            # --- load rules ---
            get_rules = ep.load()
            rules = get_rules()
            if not isinstance(rules, list):
                raise TypeError(
                    f"expected list[BaseRule], got {type(rules).__name__}"
                )
            for rule in rules:
                if not isinstance(rule, BaseRule):
                    raise TypeError(
                        f"expected BaseRule instance, got {type(rule).__name__}"
                    )
                # Detect rule_id prefix conflicts between plugins.
                prefix = "".join(c for c in rule.rule_id if c.isalpha()).upper()
                if prefix and prefix not in seen_prefixes:
                    seen_prefixes[prefix] = ep.name
                elif prefix and seen_prefixes[prefix] != ep.name:
                    logger.warning(
                        "pyrift plugin %r uses rule prefix %r which is already "
                        "claimed by plugin %r — IDs may collide",
                        ep.name,
                        prefix,
                        seen_prefixes[prefix],
                    )
            plugin_rules.extend(rules)
            logger.debug(
                "pyrift plugin %r loaded %d rule(s)", ep.name, len(rules)
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "pyrift plugin %r failed to load and will be skipped: %s",
                ep.name,
                exc,
            )
    return plugin_rules


def _check_manifest_version(manifest: object, plugin_name: str, installed: str) -> None:
    """Warn if the plugin's min_pyrift_version exceeds the installed version."""
    try:
        from .plugin import PluginManifest
        if not isinstance(manifest, PluginManifest):
            return
        required = manifest.min_pyrift_version
        if not required:
            return
        # Simple tuple comparison on "X.Y.Z" strings.
        def _ver(v: str) -> tuple[int, ...]:
            return tuple(int(x) for x in v.split(".") if x.isdigit())
        if _ver(installed) < _ver(required):
            logger.warning(
                "pyrift plugin %r requires pyrift>=%s but %s is installed; "
                "some rules may not work correctly",
                plugin_name,
                required,
                installed,
            )
    except Exception:  # noqa: BLE001, S110
        pass


def list_plugins() -> list[dict]:
    """Return metadata for all installed plugins that declare a manifest.

    Each entry is a dict with keys: ``name``, ``version``, ``runtime``,
    ``description``, ``author``, ``min_pyrift_version``, ``url``.
    Plugins without a ``pyrift.manifest`` entry point are listed with
    only their entry-point name and no other metadata.
    """
    from importlib.metadata import entry_points

    from .plugin import PluginManifest

    rules_eps = {ep.name for ep in entry_points(group="pyrift.rules")}
    manifest_eps = {ep.name: ep for ep in entry_points(group="pyrift.manifest")}

    result = []
    for name in sorted(rules_eps):
        entry: dict = {"name": name, "version": "", "runtime": "",
                       "description": "", "author": "",
                       "min_pyrift_version": "", "url": ""}
        if name in manifest_eps:
            try:
                manifest = manifest_eps[name].load()
                if isinstance(manifest, PluginManifest):
                    entry["version"] = manifest.version
                    entry["runtime"] = manifest.runtime
                    entry["description"] = manifest.description
                    entry["author"] = manifest.author
                    entry["min_pyrift_version"] = manifest.min_pyrift_version
                    entry["url"] = manifest.url
            except Exception:  # noqa: BLE001, S110
                pass
        result.append(entry)
    return result


ALL_RULES: list[BaseRule] = [*_BUILTIN_RULES, *_load_plugin_rules()]

# All rules now accept target_config (default=None). Cache on rule identity
# rather than bound method id (which changes per call).
_ACCEPTS_TARGET_CONFIG = True  # kept as flag for backwards compat

SKIP_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "env",
    "node_modules", ".tox", "dist", "build", ".eggs",
}


class ScanResult:
    """Holds all findings and analyzer failures from a scan run."""

    def __init__(
        self,
        findings: list[Finding],
        files_scanned: int,
        baseline_suppressed: int = 0,
        rule_errors: list[str] | None = None,
        base_path: str | Path | None = None,
        guard_suppressed: int = 0,
    ):
        self.findings = findings
        self.files_scanned = files_scanned
        self.baseline_suppressed = baseline_suppressed
        self.guard_suppressed = guard_suppressed
        self.rule_errors = rule_errors or []
        self.base_path = (
            Path(base_path).resolve()
            if base_path is not None
            else None
        )

    @property
    def errors(self) -> list[Finding]:
        from .finding import Severity
        return [f for f in self.findings if f.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[Finding]:
        from .finding import Severity
        return [f for f in self.findings if f.severity == Severity.WARNING]

    def breakdown(self) -> dict[str, int]:
        """Findings grouped by confidence, the way the review recommends
        presenting results instead of a single opaque score::

            {"high_confidence": 3, "medium_confidence": 4,
             "informational": 12, "analyzer_errors": 0}
        """
        from .finding import Confidence, Severity

        high = sum(1 for f in self.findings if f.confidence == Confidence.HIGH)
        medium = sum(1 for f in self.findings if f.confidence == Confidence.MEDIUM)
        info = sum(
            1
            for f in self.findings
            if f.confidence == Confidence.LOW or f.severity == Severity.INFO
        )
        return {
            "high_confidence": high,
            "medium_confidence": medium,
            "informational": info,
            "analyzer_errors": len(self.rule_errors),
        }

    def __repr__(self) -> str:
        bd = self.breakdown()
        base = (
            f"ScanResult(files={self.files_scanned}, "
            f"errors={len(self.errors)}, warnings={len(self.warnings)}, "
            f"rule_errors={len(self.rule_errors)}, "
            f"high={bd['high_confidence']}, med={bd['medium_confidence']}, "
            f"info={bd['informational']})"
        )
        if self.baseline_suppressed:
            base += f" [baseline suppressed: {self.baseline_suppressed}]"
        if self.guard_suppressed:
            base += f" [guard/shim suppressed: {self.guard_suppressed}]"
        return base


def _python_files(path: Path) -> Iterator[Path]:
    """Yield Python files in deterministic case-folded path order."""
    if path.is_file():
        if path.suffix == ".py":
            yield path
        return

    python_files: list[Path] = []

    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(
            (directory for directory in dirs if directory not in SKIP_DIRS),
            key=str.casefold,
        )

        for filename in files:
            if filename.endswith(".py"):
                python_files.append(Path(root) / filename)

    yield from sorted(
        python_files,
        key=lambda filepath: str(filepath).casefold(),
    )


def _filter_rules_for_target(
    rules: list[BaseRule],
    target_config: TargetConfig | None,
) -> list[BaseRule]:
    """Return rules applicable to the requested runtime target."""
    if target_config is None or target_config.runtime is None:
        return rules

    selected: list[BaseRule] = []

    for rule in rules:
        runtime = rule.runtime
        if isinstance(runtime, str):
            runtime = Runtime(runtime)

        if target_config.allows_runtime(runtime):
            selected.append(rule)

    return selected


# Matches:  # pyrift: ignore[CPY033]
#           # pyrift: ignore[CPY033, PPY001]
#           # pyrift: ignore (bare — suppresses all rules on the line)
_INLINE_IGNORE_RE = re.compile(
    r"#\s*pyrift\s*:\s*ignore(?:\[([^\]]*)\])?", re.IGNORECASE
)


def _parse_inline_ignores(source: str) -> dict[int, set[str] | None]:
    """Return a mapping of {1-based line number → set of rule IDs to suppress}.

    A value of ``None`` means "suppress everything on this line" (bare
    ``# pyrift: ignore`` with no brackets). A non-None set lists the
    specific rule IDs to suppress.
    """
    ignores: dict[int, set[str] | None] = {}
    for lineno, line in enumerate(source.splitlines(), start=1):
        m = _INLINE_IGNORE_RE.search(line)
        if m is None:
            continue
        ids_str = m.group(1)
        if ids_str is None:
            # Bare ignore — suppress everything
            ignores[lineno] = None
        else:
            ids = {s.strip().upper() for s in ids_str.split(",") if s.strip()}
            if ids:
                ignores[lineno] = ids
    return ignores


def _apply_per_path_overrides(
    rules: list[BaseRule],
    filepath: str | Path,
    per_path: tuple[PerPathConfig, ...],
) -> list[BaseRule]:
    """Apply ``[[tool.pyrift.per-path]]`` overrides to a rule list.

    Entries are evaluated in order; the **first** matching entry wins.
    If no entry matches, the original *rules* list is returned unchanged.
    """
    if not per_path:
        return rules

    fp = str(filepath)
    for entry in per_path:
        if entry.matches(fp):
            if entry.select is not None:
                allowed = {r.upper() for r in entry.select}
                return [r for r in rules if r.rule_id.upper() in allowed]
            if entry.ignore is not None:
                blocked = {r.upper() for r in entry.ignore}
                return [r for r in rules if r.rule_id.upper() not in blocked]
    return rules


def _apply_inline_suppressions(
    findings: list[Finding], source: str
) -> tuple[list[Finding], int]:
    """Remove findings that have a matching ``# pyrift: ignore[...]`` comment
    on the same source line.

    Returns ``(kept_findings, suppressed_count)``.
    """
    ignores = _parse_inline_ignores(source)
    if not ignores:
        return findings, 0

    kept: list[Finding] = []
    suppressed = 0
    for f in findings:
        rule_set = ignores.get(f.line)
        if rule_set is None and f.line in ignores:
            # Bare ignore — suppress everything on this line
            suppressed += 1
        elif rule_set is not None and f.rule_id.upper() in rule_set:
            suppressed += 1
        else:
            kept.append(f)
    return kept, suppressed


def _apply_guards(findings: list[Finding], tree: ast.AST) -> tuple[list[Finding], int]:
    """Suppress or downgrade findings neutralised by a detected version
    guard, implementation guard, or try/except compatibility shim.

    See :mod:`pyrift.analysis.guards` for the rationale (2026-09 review,
    points 73-78). This is a project-wide, rule-agnostic filter -- it
    does not require any individual rule to be guard-aware.
    """
    if not findings:
        return findings, 0

    index = build_guard_index(tree)
    kept: list[Finding] = []
    suppressed = 0

    for f in findings:
        # PARSE/ANALYZER diagnostics are not compatibility findings and
        # are never subject to guard suppression.
        if f.rule_id in ("PARSE", "ANALYZER001"):
            kept.append(f)
            continue

        should_suppress, reason = guard_reduces_risk(
            index,
            f.line,
            finding_runtime=f.runtime,
            affected_from=f.affected_from,
            affected_until=f.affected_until,
            category=f.category,
        )

        if should_suppress:
            suppressed += 1
            continue

        if reason:
            # Downgrade-only case (currently: TYPE_CHECKING blocks).
            f.confidence = Confidence.LOW
            f.severity = Severity.INFO
            f.context_note = reason

        kept.append(f)

    return kept, suppressed


def _scan_source_detailed(
    source: str,
    filename: str,
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
) -> tuple[list[Finding], list[str], int]:
    """Scan Python source and return findings, rule execution failures,
    and a count of findings suppressed by guard/shim detection.
    """
    rules = _filter_rules_for_target(
        rules or ALL_RULES,
        target_config,
    )

    findings: list[Finding] = []
    rule_errors: list[str] = []

    try:
        if "\x00" in source:
            from .finding import Severity

            findings.append(
                Finding(
                    file=filename,
                    line=1,
                    rule_id="PARSE",
                    title="Null bytes — file could not be parsed",
                    description=(
                        "Source code contains null bytes, which Python "
                        "cannot parse."
                    ),
                    severity=Severity.ERROR,
                    runtime=Runtime.BOTH,
                )
            )
            return findings, rule_errors, 0

        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        from .finding import Severity

        findings.append(
            Finding(
                file=filename,
                line=exc.lineno or 1,
                rule_id="PARSE",
                title="Syntax error — file could not be parsed",
                description=str(exc),
                severity=Severity.ERROR,
                runtime=Runtime.BOTH,
            )
        )
        return findings, rule_errors, 0

    for rule in rules:
        try:
            rule_findings = rule.check(
                tree,
                filename,
                target_config,
            )

            for f in rule_findings:
                # RULE_METADATA (via Finding.__post_init__) is authoritative
                # for category when the rule has been classified there.
                # BaseRule.category is only used as a fallback for rules
                # that predate/lack a metadata entry, so a blanket override
                # here can no longer silently collapse every finding to
                # "compatibility" (2026-09 review, point 2 / section 47).
                if (
                    f.category == RuleCategory.COMPATIBILITY
                    and rule.category != "compatibility"
                ):
                    f.category = rule.category

            findings.extend(rule_findings)
        except Exception as exc:
            message = (
                f"{filename}: {rule.rule_id}: "
                f"{type(exc).__name__}: {exc}"
            )
            rule_errors.append(message)
            logger.exception(
                "Rule %s failed for %s",
                rule.rule_id,
                filename,
            )

    findings, guard_suppressed = _apply_guards(findings, tree)
    findings, inline_suppressed = _apply_inline_suppressions(findings, source)
    return findings, rule_errors, guard_suppressed + inline_suppressed


def _scan_file_detailed(
    filepath: str | Path,
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
) -> tuple[list[Finding], list[str], int]:
    """Scan a single file and return findings, rule execution failures,
    and a count of findings suppressed by guard/shim detection.
    """
    filepath = Path(filepath)
    rules = _filter_rules_for_target(
        rules or ALL_RULES,
        target_config,
    )

    findings: list[Finding] = []
    rule_errors: list[str] = []

    try:
        source = filepath.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        logger.warning(
            "Skipping %s: unable to decode with UTF-8",
            filepath,
        )
        return findings, rule_errors, 0
    except OSError as exc:
        from .finding import Severity

        findings.append(
            Finding(
                file=str(filepath),
                line=1,
                rule_id="PARSE",
                title="File could not be read",
                description=(
                    "The source file could not be read by pyrift: "
                    f"{type(exc).__name__}: {exc}"
                ),
                severity=Severity.ERROR,
                runtime=Runtime.BOTH,
            )
        )
        return findings, rule_errors, 0

    return _scan_source_detailed(
        source,
        str(filepath),
        rules,
        target_config,
    )


def _scan_source_at_revision(
    filepath: str | Path,
    revision: str,
    root: str | Path = ".",
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
) -> tuple[list[Finding], list[str], int]:
    """Scan a Python file from a Git revision without modifying the worktree."""
    from .git import read_file_at_revision

    filepath = Path(filepath)
    source_bytes = read_file_at_revision(
        filepath,
        revision,
        root,
    )

    if source_bytes is None:
        return [], [], 0

    try:
        source = source_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        logger.warning(
            "Skipping %s at revision %s: unable to decode with UTF-8",
            filepath,
            revision,
        )
        return [], [], 0

    return _scan_source_detailed(
        source,
        str(filepath),
        rules,
        target_config,
    )


def scan_file(
    filepath: str | Path,
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
) -> list[Finding]:
    """Scan a single file. Returns list of Findings.

    Rule execution failures are intentionally not returned as compatibility
    findings. The directory-level :func:`scan` API exposes them through
    ``ScanResult.rule_errors`` so callers can distinguish analyzer failures
    from source-code findings.
    """
    findings, _, _ = _scan_file_detailed(filepath, rules, target_config)
    return findings


def scan_source(
    source: str,
    filename: str = "<string>",
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
) -> list[Finding]:
    """Scan Python source code given as a string.

    Useful for testing or programmatic use where the source is already in
    memory. Inline ``# pyrift: ignore[...]`` comments are honoured the same
    as when scanning a file.

    Rule execution failures are intentionally not surfaced here; use
    :func:`scan` for access to ``ScanResult.rule_errors``.
    """
    findings, _, _ = _scan_source_detailed(source, filename, rules, target_config)
    return findings


def scan(
    path: str | Path,
    rules: list[BaseRule] | None = None,
    target_config: TargetConfig | None = None,
    use_project_config: bool = True,
) -> ScanResult:
    """
    Scan a file or directory tree.

    When ``use_project_config`` is True, pyrift reads
    ``project.requires-python`` from ``pyproject.toml`` and removes
    CPython findings that cannot affect the project's supported
    Python versions.

    An explicitly supplied ``target_config`` takes precedence over
    project configuration.

    Usage::

        import pyrift

        result = pyrift.scan("./myproject")

        for finding in result.findings:
            print(finding)
    """
    path = Path(path)

    if target_config is None and use_project_config:
        target_config = load_project_targets(path)

    all_findings: list[Finding] = []
    rule_errors: list[str] = []
    files_scanned = 0
    guard_suppressed_total = 0

    # Load per-path overrides from [tool.pyrift] once for the whole scan.
    _per_path: tuple[PerPathConfig, ...] = ()
    if use_project_config:
        from .targets import load_pyrift_config as _load_cfg

        try:
            _cfg = _load_cfg(path)
            if _cfg is not None:
                _per_path = _cfg.per_path
        except (ValueError, OSError):
            pass

    for py_file in _python_files(path):
        file_rules = _apply_per_path_overrides(rules or ALL_RULES, py_file, _per_path)
        findings, file_rule_errors, guard_suppressed = _scan_file_detailed(
            py_file,
            file_rules,
            target_config,
        )
        rule_errors.extend(file_rule_errors)
        guard_suppressed_total += guard_suppressed

        if target_config is not None:
            findings = [
                finding
                for finding in findings
                if (
                    finding.runtime not in (
                        Runtime.CPYTHON,
                        Runtime.BOTH,
                    )
                    or target_config.affects_cpython(finding)
                )
            ]

        all_findings.extend(findings)
        files_scanned += 1

    all_findings.sort(
        key=lambda finding: (
            finding.file.replace("\\", "/").casefold(),
            finding.line,
            finding.col,
            finding.rule_id,
            finding.title,
        )
    )

    rule_errors.sort()

    scan_base_path = path.resolve() if path.is_dir() else path.resolve().parent

    return ScanResult(
        all_findings,
        files_scanned,
        rule_errors=rule_errors,
        base_path=scan_base_path,
        guard_suppressed=guard_suppressed_total,
    )
