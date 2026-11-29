# PyRift Public API Stability

PyRift follows [Semantic Versioning](https://semver.org/). This document
describes which symbols are considered **stable public API** (breaking
changes require a major version bump) and which are **internal** (may
change in any release).

## Stable public API

The following symbols are importable from `pyrift` and are covered by
semver guarantees:

| Symbol | Kind | Since |
|---|---|---|
| `scan` | function | 0.1.0 |
| `scan_source` | function | 0.1.0 |
| `ScanResult` | dataclass | 0.1.0 |
| `Finding` | dataclass | 0.1.0 |
| `Severity` | enum | 0.1.0 |
| `Confidence` | enum | 0.1.0 |
| `EvidenceType` | enum | 0.1.0 |
| `IntentBasis` | enum | 0.1.0 |
| `Runtime` | enum | 0.1.0 |
| `runtime_from_str` | function | 0.9.2 |
| `BaseRule` | class | 0.1.0 |
| `ALL_RULES` | list | 0.1.0 |
| `to_json` | function | 0.1.0 |
| `PluginManifest` | dataclass | 0.9.3 |

### Testing helpers (`pyrift.testing`)

| Symbol | Kind | Since |
|---|---|---|
| `run` | function | 0.9.2 |
| `run_on_file` | function | 0.9.2 |
| `assert_no_findings` | function | 0.9.2 |
| `assert_finding_at` | function | 0.9.2 |
| `make_target` | function | 0.9.2 |

## Internal / unstable

The following are **not** part of the public API and may change without
notice:

- Everything under `pyrift.scanner` (except `list_plugins`, which is
  stable as of 0.9.3)
- `pyrift.targets.TargetConfig` fields beyond `runtime`, `minimum`,
  `maximum`
- `pyrift.cli` internals (`_build_parser`, `_run_*`)
- `pyrift.plugin` internals beyond `PluginManifest`
- Anything prefixed with `_`

## `list_plugins()`

Stable as of 0.9.3. Importable as:

```python
from pyrift.scanner import list_plugins
```

Returns `list[dict[str, str]]`. Keys per entry:

| Key | Meaning |
|---|---|
| `name` | Entry-point name |
| `package` | Distribution package name |
| `version` | Installed version |
| `runtime` | From manifest, or `""` |
| `description` | From manifest, or `""` |
| `author` | From manifest, or `""` |
| `url` | From manifest, or `""` |
| `min_pyrift_version` | From manifest, or `""` |

## Versioning policy

- **Patch** (0.9.x): bug fixes, new built-in rules, documentation.
- **Minor** (0.x.0): new stable API symbols, new CLI flags (additive).
- **Major** (x.0.0): removal or incompatible change to any stable symbol.