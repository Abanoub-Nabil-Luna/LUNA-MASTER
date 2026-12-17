# -*- coding: utf-8 -*-
"""اختبارات تعميم Frost على الصفحات (النظام 29 — ux_intelligence).

تتحقق من:
1) أن قسم frost_pages_qss مربوط فعليًا في مخرج window_qss لكل ثيم صالح.
2) أن كل أسماء عناصر مركز التطبيقات والاتصالات (veio_apps_center) — بما فيها
   حقول OAuth وsecretInput — مغطاة بقواعد مشتقة من الثيم لا بقيم ثابتة.
3) أن ناتج القسم يتغير بتغير الثيم (اشتقاق فعلي من build_theme).
4) أن المعلمة direction تُقبل (rtl/ltr/None) دون كسر — سلامة RTL.
5) أن مسار الثيم الكلاسيكي محفوظ كما هو: refresh_apps_center_theme و
   _is_classic_theme قابلتان للاستيراد (main.py يستورد الأولى)، والتطبيق
   على مستوى الصفحة يبقى فارغًا خارج الكلاسيكي وبـ _CLASSIC_APPS_QSS داخله.

الاختبارات مكتوبة ولم تُشغَّل آليًا (بيئة الجلسة لا تنفذ كود المشروع) —
أوامر التشغيل على Windows بعد الدمج:
    set QT_QPA_PLATFORM=offscreen
    python -m pytest tests/test_ux_frost_pages_s29.py -v
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from luna_design.qss import frost_pages_qss, window_qss

# أسماء العناصر كما في modules/ui/veio_apps_center.py (setObjectName الفعلي)
APPS_CENTER_NAMES = [
    "veioAppsCenter", "appsTitle", "appsHint", "appTile", "appGlyph",
    "appName", "appMeta", "appDescription", "appPlus", "appSecondary",
    "appSearch", "appFilter",
]
OAUTH_NAMES = [
    "oauthClientId", "oauthClientSecret", "oauthContinue",
    "oauthProgress", "oauthScopes", "secretInput",
]
REQUIRED_NAMES = APPS_CENTER_NAMES + OAUTH_NAMES


def _second_theme_name() -> str:
    """اسم ثيم ثانٍ صالح (من أسماء الثيمات الزجاجية) لاختبار الاشتقاق."""
    from luna_design.themes import GLASS_THEME_NAMES

    for name in GLASS_THEME_NAMES:
        if name != "dark":
            return name
    return "light"


def test_frost_section_wired_into_window_qss():
    frost = frost_pages_qss("dark")
    assert frost.strip()
    window = window_qss("dark")
    assert frost in window
    assert "#veioAppsCenter" in window


@pytest.mark.parametrize("name", REQUIRED_NAMES)
def test_all_apps_center_names_covered(name):
    css = frost_pages_qss("dark")
    assert ("#" + name) in css


def test_frost_output_is_theme_derived():
    other = _second_theme_name()
    assert frost_pages_qss("dark") != frost_pages_qss(other)


@pytest.mark.parametrize("direction", [None, "rtl", "ltr"])
def test_direction_parameter_accepted(direction):
    css = frost_pages_qss("dark", None, direction)
    assert isinstance(css, str) and "#veioAppsCenter" in css


def test_app_tile_connected_state_selector_present():
    css = frost_pages_qss("dark")
    assert '#appTile[connected="true"]' in css


def test_second_theme_also_covers_apps_center():
    other = _second_theme_name()
    css = frost_pages_qss(other)
    for name in REQUIRED_NAMES:
        assert ("#" + name) in css


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_classic_path_contract_preserved(qapp, monkeypatch):
    """الكلاسيكي يبقى بتجاوزه الخاص على مستوى الصفحة، وخارجه الوراثة من الثيم."""
    from PySide6.QtWidgets import QWidget

    from modules.ui import veio_apps_center as vac

    assert callable(vac.refresh_apps_center_theme)
    assert callable(vac._is_classic_theme)
    assert isinstance(vac._CLASSIC_APPS_QSS, str) and vac._CLASSIC_APPS_QSS.strip()

    widget = QWidget()
    widget.setObjectName("veioAppsCenter")

    monkeypatch.setattr(vac, "_is_classic_theme", lambda: False)
    vac.refresh_apps_center_theme(widget)
    assert widget.styleSheet() == ""

    monkeypatch.setattr(vac, "_is_classic_theme", lambda: True)
    vac.refresh_apps_center_theme(widget)
    assert widget.styleSheet() == vac._CLASSIC_APPS_QSS


def test_open_apps_center_signature_unchanged():
    """open_apps_center ما تزال قابلة للاستيراد (نقطة دخول الصفحة بلا تغيير)."""
    from modules.ui.veio_apps_center import open_apps_center  # noqa: F401
