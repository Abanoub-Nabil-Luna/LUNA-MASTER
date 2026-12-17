# -*- coding: utf-8 -*-
"""اختبارات خريطة أيقونات التنبيهات (luna_notification_icon_map) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_notification_icon_map.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_notification_icon_map", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_map_has_five_kinds(mod):
    assert len(mod.ICON_MAP) == 5


def test_success_icon(mod):
    assert mod.icon_for_kind("success") == "icon_success"


def test_warning_icon(mod):
    assert mod.icon_for_kind("warning") == "icon_warning"


def test_error_icon(mod):
    assert mod.icon_for_kind("error") == "icon_error"


def test_info_icon(mod):
    assert mod.icon_for_kind("info") == "icon_info"


def test_sync_icon(mod):
    assert mod.icon_for_kind("sync") == "icon_sync"


def test_case_insensitive(mod):
    assert mod.icon_for_kind("SUCCESS") == "icon_success"
    assert mod.icon_for_kind("Error") == "icon_error"


def test_whitespace_trimmed(mod):
    assert mod.icon_for_kind("  sync  ") == "icon_sync"


def test_unknown_falls_back(mod):
    assert mod.icon_for_kind("mystery") == mod.DEFAULT_ICON
    assert mod.icon_for_kind("mystery") == "icon_info"


def test_empty_falls_back(mod):
    assert mod.icon_for_kind("") == "icon_info"


def test_known_kinds_matches_map(mod):
    kinds = mod.known_kinds()
    assert kinds == list(mod.ICON_MAP.keys())
    assert "success" in kinds and "sync" in kinds


def test_reject_non_string(mod):
    with pytest.raises(mod.NotificationIconError):
        mod.icon_for_kind(3)


def test_reject_none(mod):
    with pytest.raises(mod.NotificationIconError):
        mod.icon_for_kind(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.NotificationIconError, ValueError)
