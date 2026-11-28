"""
pyrift.plugin
~~~~~~~~~~~~~
Optional plugin metadata that PyRift-based plugins can declare.

Plugin authors declare a ``PluginManifest`` in their package so PyRift
can surface it in ``pyrift list-plugins`` and perform version
compatibility checks at load time.

Usage in a plugin package::

    # myplugin/__init__.py
    from pyrift.plugin import PluginManifest

    MANIFEST = PluginManifest(
        name="pyrift-graalpy",
        version="1.0.0",
        runtime="graalpy",
        description="PyRift rules for GraalPy compatibility",
        author="GraalPy Team",
        min_pyrift_version="0.9.2",
    )

    def get_rules():
        from .rules import GraalPyCtypesRule
        return [GraalPyCtypesRule()]

Then register in ``pyproject.toml``::

    [project.entry-points."pyrift.rules"]
    graalpy = "myplugin:get_rules"

    [project.entry-points."pyrift.manifest"]
    graalpy = "myplugin:MANIFEST"
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PluginManifest:
    """Optional metadata a plugin declares about itself.

    PyRift reads this via the ``pyrift.manifest`` entry-point group.
    Declaring a manifest is **not required** — plugins without one still
    load and run normally.  The manifest is only needed if you want your
    plugin to appear in ``pyrift list-plugins`` with rich metadata, or
    if you want PyRift to warn users when your plugin requires a newer
    version of PyRift than is installed.

    Parameters
    ----------
    name:
        Human-readable plugin name, e.g. ``"pyrift-graalpy"``.
    version:
        Plugin version string, e.g. ``"1.0.0"``.
    runtime:
        The runtime this plugin targets, e.g. ``"graalpy"``.  Should
        match the ``runtime`` attribute on the plugin's rules.
    description:
        One-line description shown in ``pyrift list-plugins``.
    author:
        Plugin author name or organisation.
    min_pyrift_version:
        Minimum PyRift version required, e.g. ``"0.9.2"``.  PyRift
        will warn (but not abort) if the installed PyRift is older.
    url:
        URL to the plugin's homepage or repository.
    extra:
        Arbitrary key/value metadata for plugin-specific use.
    """

    name: str = ""
    version: str = ""
    runtime: str = ""
    description: str = ""
    author: str = ""
    min_pyrift_version: str = ""
    url: str = ""
    extra: dict[str, str] = field(default_factory=dict)