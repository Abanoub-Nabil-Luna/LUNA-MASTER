# -*- coding: utf-8 -*-
"""اختبارات اكتشاف إضافات VEIO — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_plugin_discovery.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_plugin_discovery", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def manifest(**overrides):
    base = {"id": "weather", "version": "1.2.3", "entry": "plugins/weather/main.py",
            "permissions": ["net"], "signature": "a" * 8}
    base.update(overrides)
    return base


def test_parse_version_accepts_and_rejects(mod):
    assert mod.parse_version("1.2.3") == (1, 2, 3)
    assert mod.parse_version(" 0.0.1 ") == (0, 0, 1)
    for bad in ("1.2", "v1.2.3", "1.2.3.4", "", "أ.ب.ج"):
        with pytest.raises(mod.ManifestError):
            mod.parse_version(bad)


def test_structural_rejects(mod):
    discoverer = mod.PluginDiscoverer({"weather": "a" * 8})
    verdict = discoverer.inspect(manifest(id="Bad Id"))
    assert verdict.action == "reject" and not verdict.ok
    verdict = discoverer.inspect(manifest(version="9"))
    assert any("إصدار" in reason for reason in verdict.reasons)
    verdict = discoverer.inspect(manifest(entry="../escape/main.py"))
    assert any("دخول" in reason for reason in verdict.reasons)
    verdict = discoverer.inspect(manifest(permissions=["teleport"]))
    assert any("غير معروف" in reason for reason in verdict.reasons)
    verdict = discoverer.inspect(manifest(signature="  "))
    assert any("توقيع مفقود" in reason for reason in verdict.reasons)


def test_unknown_permission_list_shape(mod):
    discoverer = mod.PluginDiscoverer()
    verdict = discoverer.inspect(manifest(permissions="net"))
    assert verdict.action == "reject"


def test_signed_plugin_accepted(mod):
    discoverer = mod.PluginDiscoverer({"weather": "a" * 8})
    verdict = discoverer.inspect(manifest())
    assert verdict.action == "accept" and verdict.reasons == ()


def test_unsigned_unprivileged_quarantined(mod):
    discoverer = mod.PluginDiscoverer()
    verdict = discoverer.inspect(manifest(signature=""))
    assert verdict.action == "quarantine"


def test_unsigned_privileged_rejected(mod):
    discoverer = mod.PluginDiscoverer()
    verdict = discoverer.inspect(manifest(signature="", permissions=["fs_read", "shell"]))
    assert verdict.action == "reject"
    assert any("مميزة" in reason for reason in verdict.reasons)


def test_signature_mismatch_rejected(mod):
    discoverer = mod.PluginDiscoverer({"weather": "b" * 8})
    verdict = discoverer.inspect(manifest())
    assert verdict.action == "reject"
    assert any("لا تطابق" in reason for reason in verdict.reasons)


def test_privileged_signed_accepted(mod):
    discoverer = mod.PluginDiscoverer({"admin-tool": "c" * 8})
    verdict = discoverer.inspect(manifest(id="admin-tool", permissions=["fs_write", "secrets_read"]))
    assert verdict.action == "accept"


def test_add_trusted_enables_accept(mod):
    discoverer = mod.PluginDiscoverer()
    verdict = discoverer.inspect(manifest())
    assert verdict.action == "quarantine"
    discoverer.add_trusted("weather", "A" * 8)  # يُطبَّع إلى صغير
    assert discoverer.inspect(manifest()).action == "accept"
    with pytest.raises(mod.ManifestError):
        discoverer.add_trusted(" ", "x")


def test_discover_batch_sorting_and_counts(mod):
    discoverer = mod.PluginDiscoverer({"beta": "b" * 8})
    report = discoverer.discover([
        manifest(id="beta", signature="b" * 8),
        manifest(id="alpha", signature=""),
        manifest(id="gamma", signature="wrong"),
    ])
    assert [verdict.plugin_id for verdict in report["accepted"]] == ["beta"]
    assert [verdict.plugin_id for verdict in report["quarantined"]] == ["alpha"]
    assert [verdict.plugin_id for verdict in report["rejected"]] == ["gamma"]
    assert report["counts"] == {"accept": 1, "quarantine": 1, "reject": 1}


def test_empty_report_shape(mod):
    report = mod.PluginDiscoverer().discover([])
    assert report["counts"] == {"accept": 0, "quarantine": 0, "reject": 0}
    assert report["accepted"] == [] and report["rejected"] == [] and report["quarantined"] == []
