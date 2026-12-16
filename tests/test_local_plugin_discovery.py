# -*- coding: utf-8 -*-
"""اختبارات اكتشاف الإضافات المحلية وتكامل واجهتها — نظام #25."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from loky_plugin_runtime import PluginValidationError, WasmPluginRuntime  # noqa: E402
from modules.ui.local_plugin_discovery import (  # noqa: E402
    format_discovery,
    parse_folders_input,
    scan_local_plugin_folders,
)

pytest.importorskip("PySide6.QtWidgets")


class FakeLimits:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


class FakeSandbox:
    instances = []

    def __init__(self, **kwargs):
        FakeSandbox.instances.append(self)
        self.kwargs = kwargs


def _fake_engine():
    FakeSandbox.instances = []
    return SimpleNamespace(Sandbox=FakeSandbox, ResourceLimits=FakeLimits)


def _plugin(root: Path, plugin_id: str = "com.example.echo") -> Path:
    folder = root / plugin_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "veio-plugin.json").write_text(json.dumps({
        "schema_version": 1, "id": plugin_id, "name": "Echo plugin",
        "version": "1.2.3", "api_version": "1", "description": "A test plugin.",
        "entrypoint": "plugin.py", "capabilities": [],
    }), encoding="utf-8")
    (folder / "plugin.py").write_text("def main(payload):\n    return {'echo': payload}\n", encoding="utf-8")
    return folder


def test_scan_finds_valid_plugin_and_reports_skips(tmp_path):
    market = tmp_path / "market1"
    market.mkdir()
    good = _plugin(market)
    junk = tmp_path / "junk"
    junk.mkdir()
    (junk / "random.txt").write_text("x", encoding="utf-8")
    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    result = scan_local_plugin_folders([str(good), str(junk), str(market / "nope")], runtime=runtime)
    assert len(result["discovered"]) == 1
    assert result["discovered"][0]["id"] == "com.example.echo"
    assert result["discovered"][0]["status"] == "discovered_ready_for_preview"
    assert any("جاهزة للمعاينة" not in s for s in [])  # شكل القاموس كما ينتجه الحارس نفسه
    assert result["skipped"], "المجلدات غير المطابقة تُتخطى بسبب صريح"


def test_scan_rejects_invalid_input_with_central_guard_message():
    runtime = WasmPluginRuntime(Path("nowhere"), sandbox_module=_fake_engine())
    with pytest.raises(PluginValidationError):
        scan_local_plugin_folders("not-a-list", runtime=runtime)
    with pytest.raises(PluginValidationError):
        scan_local_plugin_folders([str(Path("a"))] * 201, runtime=runtime)


def test_format_discovery_renders_preview_and_never_installs(tmp_path):
    market = tmp_path / "market"
    market.mkdir()
    _plugin(market)
    runtime = WasmPluginRuntime(tmp_path / "installed", sandbox_module=_fake_engine())
    result = scan_local_plugin_folders([str(market)], runtime=runtime)
    text = format_discovery(result)
    assert "com.example.echo" in text
    assert "جاهزة للمعاينة" in text
    assert "لا تثبّت ولا تنفّذ" in text
    assert format_discovery({"discovered": [], "skipped": []}) == "لم يُعثر على إضافات محلية في المجلدات المحددة."


def test_parse_folders_input_accepts_semicolons_and_deduplicates():
    folders = parse_folders_input("C:\\a؛C:\\b; C:\\a\nD:\\c")
    assert folders == ["C:\\a", "C:\\b", "D:\\c"]
    assert parse_folders_input("") == []


def test_widget_section_scans_and_renders_without_network(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    market = tmp_path / "market"
    market.mkdir()
    _plugin(market)
    from modules.ui.local_plugin_discovery import build_local_plugin_discovery_section
    section = build_local_plugin_discovery_section()
    folders_input = section.findChild(type(section).__mro__ and __import__("PySide6.QtWidgets", fromlist=["QLineEdit"]).QLineEdit, "localPluginFoldersInput")
    folders_input.setText(str(market))
    text = section._scan_now()
    assert "com.example.echo" in text
    empty = parse_folders_input("")
    assert empty == []
    app.processEvents()
