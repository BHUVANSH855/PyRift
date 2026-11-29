## Unreleased

### Added
- `docs/extending.md`: comprehensive plugin author guide covering package
  layout, rule authoring, entry-point registration, `PluginManifest`,
  `pyrift.testing` helpers, custom runtimes, `TargetConfig` filtering,
  naming conventions, CI setup, and PyPI publishing.

## [0.9.2] - 2026-11-26

### Added
- Plugin system: third-party packages can now ship PyRift rule sets via the
  `pyrift.rules` entry-point group (`importlib.metadata`, zero new dependencies).
  A broken plugin logs a warning and is skipped — it never crashes a scan.
- `BaseRule` and `Severity` are now part of the public API, exported directly
  from `pyrift` for plugin authors.
- `docs/plugins.md`: plugin authoring guide with quick-start and full
  `BaseRule` interface reference.

### Verification
- 2438 tests total
## [0.9.1] - 2026-11-09

### Added
- Rule-ID permanence policy: tombstone entries for retired IDs CPY021, CPY052,
  CPY056 permanently reserve those slots; `pyrift explain <retired-id>` now
  prints a helpful retirement message instead of "unknown rule". (`CONTRIBUTING.md`
  updated with the conservation policy.)
- `Finding.whatsnew_ref` and `Finding.gh_issue` dataclass fields, populated from
  `RULE_METADATA`. `Finding.whatsnew_url` property constructs the full CPython
  What's New URL from `whatsnew_ref`. `_metadata()` gains `docs_url`, `whatsnew_ref`,
  and `gh_issue` keyword parameters so documentation links are centralised in one
  place rather than scattered across rule modules.
- `--only-documented` scan flag: filters results to findings backed by a documented
  or deprecated intent basis (PEP, official docs, explicit deprecation path).
- `Finding.is_documented_change` property: `True` when `intent_basis` is
  `DOCUMENTED` or `DEPRECATION`.
- `pyrift explain` now displays the What's New URL and CPython issue tracker link
  when present in `RULE_METADATA`.
- `Finding.confidence_tier` property: stable single-key alias for the aggregate
  confidence (minimum of claim and detection confidence). Added to `to_dict()`,
  `to_text()` output, and SARIF `properties` bag.

### Fixed (audit/pre-core-dev-fixes)
- `pyproject.toml`: email typo corrected; development status bumped to Beta;
  Changelog and Documentation URLs added to `[project.urls]`.
- `CONTRIBUTING.md`: stale rule ID ranges updated to CPY001..CPY078 and
  PPY001..PPY053; next-free-ID guidance corrected to CPY079+ / PPY054+.
- `docs/rules.md`: `scripts/generate_docs.py` now surfaces `affected_versions`,
  `whatsnew_ref`, `gh_issue`, `contract_status`, and `intent_basis` for every
  rule; previously these metadata fields were silently ignored.
- `RULE_METADATA`: tombstone entries added for PPY020, PPY046, PPY048 (all three
  stub rule files now have permanent slot reservations, consistent with CPY021,
  CPY052, CPY056); CPY058–CPY061 intentional gap documented inline.
- `RULE_METADATA`: `affected_versions` backfilled for all 48 PyPy rules
  (`>=pypy7.3` for 46 rules; `>=pypy7.3.7` for PPY041; `>=pypy7.3.11` for
  PPY051); `CPY008` corrected to `<3.10`.
- Tombstone smoke tests added for CPY052, PPY020, PPY046, PPY048; expanded
  tests for CPY003 (2→6), CPY005 (2→6), PPY048 (3→4).
- 1960 tests total

## [0.9.0] - 2026-09-19

- Expanded compatibility analysis and project configuration.
- Hardened compatibility rules and analysis behavior.
- Improved scanning, evidence, documentation, and project quality checks.
- Updated project configuration and release tooling.
- 1645 tests total

## [0.8.0] - 2026-08-26

### Added
- `CPY046` - open() without encoding= (platform-dependent before 3.15)
- `CPY047` - collections.abc.ByteString removed in Python 3.15
- `CPY048` - concurrent.interpreters requires Python 3.14+
- `CPY049` - compression.zstd requires Python 3.14+
- `CPY050` - PurePath.is_reserved() deprecated in 3.13, removed in 3.15
- `CPY051` - Global mutable state unsafe in free-threaded Python 3.13+

- `CPY053` - typing.get_overloads() requires Python 3.11+
- `CPY054` - int() no longer delegates to __trunc__() in Python 3.14
- `CPY055` - NotImplemented in boolean context raises TypeError in 3.14
- `CPY057` - pickle default protocol changed to 5 in Python 3.14
- `CPY062` - string.templatelib requires Python 3.14+
- `CPY063` - annotationlib requires Python 3.14+
- `CPY064` - Deprecated AST node types removed in Python 3.14
- `CPY065` - pkgutil.find_loader()/get_loader() removed in Python 3.14
- `CPY066` - asyncio child watcher classes removed in Python 3.14
- `CPY067` - typing.NamedTuple keyword syntax deprecated in 3.13, removed in 3.15
- `CPY068` - typing.no_type_check_decorator deprecated in 3.13, removed in 3.15
- `CPY069` - asyncio.iscoroutinefunction() deprecated in Python 3.14
- `CPY070` - asyncio event loop policy deprecated in Python 3.14
- `CPY071` - pty.master_open()/slave_open() removed in Python 3.14
- `CPY072` - importlib.abc resource classes removed in Python 3.14
- `CPY073` - sqlite3.version/version_info removed in Python 3.14
- `CPY074` - code.__lnotab__ deprecated in Python 3.10 (PEP 626)
- `CPY075` - http.server.CGIHTTPRequestHandler deprecated in 3.13, removed in 3.15
- `CPY076` - ssl.wrap_socket() removed in Python 3.12
- `CPY077` - typing.TypedDict functional syntax deprecated in 3.13, removed in 3.15

- `PPY047` - ctypes.util.find_library() unreliable on PyPy
- `PPY048` - sys.getsizeof() returns different values on PyPy
- `PPY049` - GC behavior differs between PyPy and CPython
- `PPY051` - code.__lnotab__ deprecated on PyPy
- `PPY052` - importlib.abc resource classes may differ on PyPy
- `PPY053` - functools.lru_cache thread safety differs on PyPy
- `pyrift.analysis` - shared AST utilities (imports, calls, scope)
- Version-guard awareness - imports inside `if sys.version_info >=` not flagged
- Dynamic import detection - `importlib.import_module()` and `__import__()`
- Golden benchmark suite - 81/81 cases, CI precision gate
- Self-scan quality gate - 120 files, 0 findings
- Corpus benchmark - reviewed corpus gate covering third-party and standard-library packages
- Runtime differential harness - 5 rules verified across 6 Python versions
- Release gate - lint, tests, benchmarks, self-scan, corpus, documentation, and package checks must pass before PyPI publish
- Confidence field - HIGH/MEDIUM/LOW independent of severity
- `by_statement()` dedup - multi-name from imports produce one finding
- BOM-safe scanning - utf-8-sig encoding, 0 parse errors on BOM files
- ASCII-safe output - no Windows console encoding crashes

### Removed
- `CPY052` - threading.local() atomicity in free-threaded 3.13+ (wrong detector — threading.local is per-thread, not shared)
- `PPY046` - __debug__ constant behaviour differs with -O on PyPy (obsolete — PyPy 7.2.0+ aligns with CPython)

### Quality gates & portability
- Rule-robustness fuzz harness (`benchmark/fuzz_harness.py`) - 62 constructs
  x 101 rules, zero crashes on valid Python
- Coverage gate - CI enforces `--cov-fail-under=95` (overall coverage ~98%)
- CI expands to **Windows and macOS** runners (in addition to Ubuntu) across
  CPython 3.10-3.14 + experimental 3.15 + PyPy 3.11
- Platform-parameterized tests (`tests/test_platform.py`) for OS-sensitive
  rules (CPY046, CPY050, PPY039) validated consistently on Linux/macOS/Windows
- Corpus benchmark expanded 7 → 10 packages (adds `urllib`, `json`,
  `collections`)
- Runtime harness now registers 7 rules (adds CPY022, CPY038) and gracefully
  `[SKIP]`s rules whose probe data is unavailable on a given version
- CPY051 branch coverage raised 86% → 98% (removed dead collector, +26 tests)
- PPY009 now flags `id()` passed to known retaining methods
  (`.append`/`.add`/`.insert`/...) alongside retained/comparison contexts

### Documentation
- README: expanded Git-aware scanning + new "Features" section (dynamic import,
  version-guard awareness, confidence/evidence model, import dedup,
  target-aware filtering, fuzz guarantee)
- `compatibility-benchmark/README.md` documents the probe-data artifacts
- `docs/archive/README.md` indexes superseded reports
- CPY051 docstring documents its conservative synchronization heuristics

### Maintainer & release engineering
- Evidence/confidence drift gate - inventory test asserts every rule resolves
  to a supported confidence and unreviewed rules default conservatively
- Version-sync gate - `check_docs.py` now verifies
  `__version__` == pyproject == README == CHANGELOG in addition to test count
- Trusted publishing - release switched from a long-lived API token to
  OIDC/trusted publishing (`pypa/gh-action-pypi-publish`)
- `py.typed` marker ships in the wheel (PEP 561 typed-package support)
- CI test job parallelizable with `pytest-xdist` (`-n auto`)
- Issue templates (bug report + feature request) and a pull-request template
- README links the Security Policy (SECURITY.md)

### Coverage hardening (iterate-to-10 pass)
- Overall test coverage raised to **99%** (800 tests)
- Rule coverage to 100%: CPY001, CPY023, PPY001; to 95-96%: PPY016, PPY020
- PPY009 raised to 93%; `analysis/imports.py`, `analysis/scope.py` to 100%
- `cli.py` to 98%, `targets.py` to 97%
- Added `tests/test_analysis_imports.py` covering `by_statement`, `alias_for`,
  `has_name_from`, version-guard `get()`, and dynamic-import detection
- Added conservative-default + metadata-validation assertions to the rule
  inventory gate

### Fixed
- CPY057: protocol=None now correctly flagged (same as no protocol)
- CPY057: pickle.Pickler() now detected
- PPY009: no longer flags id() used as dict key or local dedup variable
- PPY043: removed from ALL_RULES (not actionable)
- CPY041: no longer flags bare `a | b` (ambiguous - could be bitflags)
- CPY023: no false positive when set_start_method already called
- CPY029: no false positive on print(locals())
- PPY016: no false positive on self.__dict__ inside class methods
- PPY024: only flags when timeit result stored
- PPY034: only flags when hash result stored or compared
- PPY038: only flags when decimal context modified
- cpy050 filename typo fixed (purepatth → purepath)
- 15 BOM-corrupted files stripped
- Duplicate findings from multi-name from imports fixed

### Changed
- 1625 tests total
- 22 rules migrated to shared pyrift.analysis utilities
- docs/rules.md auto-generated (118/118 rules documented)
- README stats auto-generated by scripts/generate_docs.py

---

# Changelog

All notable changes to pyrift are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [0.7.0] - 2026-08-25

### Added
- Baseline transparency - suppressed finding count now shown in all output formats
- Text output: `Baseline suppressed: N finding(s)` when baseline is active
- JSON output: `baseline_suppressed` field in summary
- Markdown output: `Baseline suppressed` row in summary table

### Changed
- Version bumped to 0.7.0
- `ScanResult` now carries `baseline_suppressed` count
- 392 tests - all passing

---

## [0.6.0] - 2026-08-25

### Added
- `pyrift/targets.py` - target-aware Python version filtering
- `pyrift/baseline.py` - baseline engine for suppressing known findings
- `pyrift/fingerprint.py` - stable finding fingerprints for baseline matching
- CLI flags: `--python-min`, `--python-max`, `--no-project-config`
- `pyproject.toml` `requires-python` detection for automatic target config
- 76 new tests covering targets, baseline, fingerprinting, CLI, and E2E

### Fixed
- `CPY022` - no longer evaluates `~bool` during analysis (was triggering its own deprecation warning)
- `CPY038` - corrected version boundary
- `PPY014` - reduced false positives (now requires static string evidence)
- `PPY031` - hardened identity comparison detection
- `PPY041` - expanded test coverage
- `PPY044` - reduced noise (only reports when exception variable is used after handler)

### Changed
- Version bumped to 0.6.0
- Scanner now filters findings based on project Python version targets
- 392 tests total

---

## [0.5.0] - 2026-08-25

### Added - CPython rules
- `CPY019` - `distutils` removed in Python 3.12+
- `CPY020` - `datetime.UTC` requires Python 3.11+
- `CPY021` - `asyncio.iscoroutinefunction()` deprecated since 3.12
- `CPY022` - Bitwise inversion on bool deprecated in 3.12
- `CPY023` - `multiprocessing` default fork start method changing in 3.14
- `CPY024` - `typing.TypeGuard` requires Python 3.10+
- `CPY025` - `typing.ParamSpec` requires Python 3.10+
- `CPY026` - `typing.io` and `typing.re` removed in Python 3.13
- `CPY027` - `locale.resetlocale()` removed in Python 3.13
- `CPY028` - `lib2to3` removed in Python 3.13
- `CPY029` - `locals()` semantics changed in Python 3.13
- `CPY030` - `sys.path` no longer accepts bytes in Python 3.11+
- `CPY031` - `typing.assert_never` requires Python 3.11+
- `CPY032` - `typing.reveal_type` requires Python 3.11+
- `CPY033` - `pathlib.Path.is_relative_to()` requires Python 3.9+
- `CPY034` - `int.bit_count()` requires Python 3.10+
- `CPY035` - `str.removeprefix/removesuffix` requires Python 3.9+
- `CPY036` - `datetime.utcnow()` deprecated since Python 3.12
- `CPY037` - `datetime.utcfromtimestamp()` deprecated since Python 3.12
- `CPY038` - `asyncio.get_event_loop()` raises RuntimeError in Python 3.12+
- `CPY039` - `zoneinfo` module requires Python 3.9+
- `CPY040` - `graphlib` module requires Python 3.9+
- `CPY041` - dict `|` merge operator requires Python 3.9+
- `CPY042` - `aiter()` and `anext()` builtins require Python 3.10+
- `CPY043` - `math.lcm()` requires Python 3.9+
- `CPY044` - `math.gcd()` multi-arg form requires Python 3.9+
- `CPY045` - NaN hash behaviour changed in Python 3.10

### Added - PyPy rules
- `PPY008` - `threading.local()` cleanup timing differs on PyPy
- `PPY009` - `id()` values not stable across GC cycles on PyPy
- `PPY010` - `gc.collect()` behaviour differs on PyPy
- `PPY011` - `array.array('u')` type code removed in Python 3.13
- `PPY012` - Overriding built-in methods behaves differently on PyPy
- `PPY013` - `sys.getsizeof()` raises `TypeError` on PyPy
- `PPY014` - String concatenation in loops is O(n²) on PyPy
- `PPY015` - Generator cleanup timing differs on PyPy
- `PPY016` - Instance `__dict__` ordering not guaranteed on PyPy
- `PPY017` - Adding `__del__` to existing class not called on PyPy
- `PPY018` - `sys.setrecursionlimit()` behaviour differs on PyPy
- `PPY019` - `float('nan')` identity differs between CPython and PyPy
- `PPY020` - `dict(**kwargs)` requires string keys on PyPy and Python 3
- `PPY021` - Socket not closed promptly on PyPy
- `PPY022` - `PYTHONHASHSEED=0` has no effect on PyPy
- `PPY023` - `inspect.ismethod()` returns different results on PyPy
- `PPY024` - `timeit` reports average not minimum on PyPy
- `PPY025` - Set iteration order differs between CPython and PyPy
- `PPY026` - `__builtins__` is always a module on PyPy
- `PPY027` - Deleting module/class attributes is slower on PyPy
- `PPY028` - `readline.parse_and_bind()` silently ignored on PyPy
- `PPY029` - Assigning to `__builtins__` has no effect on PyPy
- `PPY030` - `sys.flags` values may differ between CPython and PyPy
- `PPY031` - Integer `is` identity semantics differ on PyPy
- `PPY032` - Mutating dict keys raises `RuntimeError` on PyPy
- `PPY033` - Exceptions in `__del__` appear at unpredictable times on PyPy
- `PPY034` - `hash()` values may differ between CPython and PyPy
- `PPY035` - C extension packages may not work correctly on PyPy
- `PPY036` - `open()` line buffering behaves differently on PyPy
- `PPY037` - `os.urandom()` source may differ on PyPy
- `PPY038` - `decimal` module uses different backend on PyPy
- `PPY039` - `os.fork()` may not work correctly on all PyPy platforms
- `PPY040` - `subprocess.PIPE` buffering may cause deadlocks on PyPy
- `PPY041` - dict `|` operator requires PyPy 7.3.7+
- `PPY042` - `print(flush=True)` may not flush immediately on PyPy
- `PPY043` - `__slots__` memory savings differ on PyPy
- `PPY044` - Exception variable cleanup timing differs on PyPy
- `PPY045` - `sys.settrace()` disables JIT on PyPy

### Changed
- Version bumped to 0.5.0
- Test suite restructured - one file per rule in `tests/cpython/` and `tests/pypy/`
- 316 tests total
- `scanner.py` updated - now 90 rules in `ALL_RULES`

---

## [0.4.0] - 2026-08-24

### Added
- `CPY011` - `typing.Self` requires Python 3.11+ (PEP 673)
- `CPY012` - `typing.LiteralString` requires Python 3.11+ (PEP 675)
- `CPY013` - `typing.override` requires Python 3.12+ (PEP 698)
- 9 new tests - now 79 tests total

### Changed
- Version bumped to 0.4.0
- `scanner.py` updated - now 20 rules registered in `ALL_RULES`

---

## [0.3.1] - 2026-08-24

### Fixed
- `CPY001` false positive - dict view comparisons against `set` and
  `frozenset` are now correctly skipped
- Rule description updated to clarify the actual risk pattern
- 3 new tests added covering the false positive cases - now 70 tests

---

## [0.3.0] - 2026-08-24

### Added
- `CPY008` - `__slots__` may not prevent `__dict__` with non-trivial base classes
- `CPY009` - `ExceptionGroup` / `BaseExceptionGroup` requires Python 3.11+ (PEP 654)
- `CPY010` - `@dataclass(slots=True)` requires Python 3.10+
- `PPY005` - File write without explicit flush may lose data on PyPy
- `PPY006` - Monkey-patching built-in types behaves differently on PyPy
- `PPY007` - `sys.intern()` identity guarantees differ on PyPy
- Extended test suite - now 67 tests
- Complete documentation - README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT
- Full rule reference - `docs/rules.md`
- GitHub Actions - automated tests on Python 3.10, 3.11, 3.12, 3.13
- GitHub Actions - automated PyPI publish on version tags

### Changed
- Version bumped to 0.3.0
- `scanner.py` updated - now 17 rules registered in `ALL_RULES`

---

## [0.2.0] - 2026-08-24

### Added
- `CPY004` - `tomllib` requires Python 3.11+ (PEP 680)
- `CPY005` - `match/case` structural pattern matching requires Python 3.10+ (PEP 634)
- `CPY006` - `asyncio.timeout()` and `asyncio.TaskGroup` require Python 3.11+
- `CPY007` - 21 modules removed from stdlib in Python 3.13 (PEP 594)
- `PPY003` - `sys.getrefcount()` returns meaningless dummy value on PyPy
- `PPY004` - `weakref.proxy()` raises `ReferenceError` unpredictably on PyPy
- Extended test suite - now 45 tests

### Changed
- Version bumped to 0.2.0
- `scanner.py` updated - now 11 rules registered in `ALL_RULES`

---

## [0.1.0] - 2026-08-24

### Added
- Initial release
- `CPY001` - Dict ordering assumption
- `CPY002` - `Exception.add_note()` requires Python 3.11+
- `CPY003` - `X | Y` union type syntax requires Python 3.10+
- `PPY001` - Relying on `__del__` for resource cleanup breaks on PyPy
- `PPY002` - `ctypes` usage may silently fail on PyPy
- Core scanner engine - AST-based, zero dependencies
- CLI - `pyrift scan .` with text, JSON, Markdown output
- JSON, Markdown, plain text reporters
- 26 tests passing
- MIT license
