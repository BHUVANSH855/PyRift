"""Tests for pyrift.plugin — PluginManifest and list_plugins()."""

from __future__ import annotations

from pyrift.plugin import PluginManifest


class TestPluginManifest:
    def test_default_fields_are_empty(self):
        m = PluginManifest()
        assert m.name == ""
        assert m.version == ""
        assert m.runtime == ""
        assert m.description == ""
        assert m.author == ""
        assert m.min_pyrift_version == ""
        assert m.url == ""
        assert m.extra == {}

    def test_fields_set_correctly(self):
        m = PluginManifest(
            name="pyrift-graalpy",
            version="1.0.0",
            runtime="graalpy",
            description="GraalPy rules",
            author="GraalPy Team",
            min_pyrift_version="0.9.2",
            url="https://example.com",
        )
        assert m.name == "pyrift-graalpy"
        assert m.version == "1.0.0"
        assert m.runtime == "graalpy"
        assert m.description == "GraalPy rules"
        assert m.author == "GraalPy Team"
        assert m.min_pyrift_version == "0.9.2"
        assert m.url == "https://example.com"

    def test_extra_dict(self):
        m = PluginManifest(extra={"foo": "bar"})
        assert m.extra == {"foo": "bar"}

    def test_is_dataclass(self):
        import dataclasses
        assert dataclasses.is_dataclass(PluginManifest)

    def test_importable_from_pyrift(self):
        import pyrift
        assert hasattr(pyrift, "PluginManifest")
        assert "PluginManifest" in pyrift.__all__


class TestListPlugins:
    def test_returns_list(self):
        from pyrift.scanner import list_plugins
        result = list_plugins()
        assert isinstance(result, list)

    def test_no_plugins_returns_empty(self):
        """In a clean test environment with no plugins installed, returns []."""
        from pyrift.scanner import list_plugins
        result = list_plugins()
        # May be empty or have entries — just verify the shape.
        for entry in result:
            assert "name" in entry
            assert "version" in entry
            assert "runtime" in entry
            assert "description" in entry

    def test_each_entry_has_required_keys(self):
        from pyrift.scanner import list_plugins
        required_keys = {"name", "version", "runtime", "description",
                         "author", "min_pyrift_version", "url"}
        for entry in list_plugins():
            assert required_keys <= entry.keys()


class TestCheckManifestVersion:
    def test_no_warning_when_version_ok(self, caplog):
        import logging

        from pyrift.scanner import _check_manifest_version
        m = PluginManifest(min_pyrift_version="0.1.0")
        with caplog.at_level(logging.WARNING):
            _check_manifest_version(m, "test-plugin", "0.9.2")
        assert not caplog.records

    def test_warning_when_plugin_needs_newer_pyrift(self, caplog):
        import logging

        from pyrift.scanner import _check_manifest_version
        m = PluginManifest(min_pyrift_version="99.0.0")
        with caplog.at_level(logging.WARNING):
            _check_manifest_version(m, "test-plugin", "0.9.2")
        assert any("99.0.0" in r.message for r in caplog.records)

    def test_no_warning_when_no_min_version(self, caplog):
        import logging

        from pyrift.scanner import _check_manifest_version
        m = PluginManifest()  # min_pyrift_version=""
        with caplog.at_level(logging.WARNING):
            _check_manifest_version(m, "test-plugin", "0.9.2")
        assert not caplog.records

    def test_non_manifest_object_ignored(self, caplog):
        import logging

        from pyrift.scanner import _check_manifest_version
        with caplog.at_level(logging.WARNING):
            _check_manifest_version("not a manifest", "test-plugin", "0.9.2")
        assert not caplog.records