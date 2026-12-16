"""اختبارات FrostSurfaceObserver — تعميم سطح Frost على كل النوافذ العليا (نظام 29).

تعمل offscreen بالكامل عبر حقن واجهات مزيفة (ui/glass) — بلا ويندوز ولا blur حقيقي.
"""
import os
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from modules.ui.frost_surface_observer import FrostSurfaceObserver


class _FakeUI:
    LIGHT_THEMES = ("light", "frost")

    def __init__(self, theme="frost_dark"):
        self._theme = theme

    def theme_name(self):
        return self._theme

    def palette(self):
        return {"bg": "#101418"}


class _FakeGlass:
    def __init__(self, mode="acrylic"):
        self.mode = mode
        self.applied = []
        self.refreshed = []
        self.fail = False

    def apply(self, widget, dark, bg):
        if self.fail:
            raise RuntimeError("glass backend boom")
        self.applied.append((widget.objectName(), dark, bg))
        return self.mode

    def glass_background_qss(self, mode, bg, dark):
        return f"GLASS[{mode}|{bg}|{int(dark)}]"

    def refresh(self, widget, dark, bg):
        self.refreshed.append((widget.objectName(), dark, bg))
        return True


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


def _observer(qapp, ui=None, glass=None, main_window=None):
    return FrostSurfaceObserver(qapp, main_window, ui or _FakeUI(), glass or _FakeGlass())


def test_dialog_gets_glass_surface(qapp):
    glass = _FakeGlass()
    obs = _observer(qapp, glass=glass)
    dlg = QDialog()
    dlg.setObjectName("dlg1")
    dlg.show()
    qapp.processEvents()
    assert dlg.property("frost_surface_applied") is True
    assert dlg.styleSheet().startswith("GLASS[acrylic|")
    assert "|1]" in dlg.styleSheet()  # ثيم داكن
    assert len(glass.applied) == 1
    assert obs.tracked_count() == 1


def test_main_window_is_skipped(qapp):
    glass = _FakeGlass()
    main = QWidget()
    obs = _observer(qapp, glass=glass, main_window=main)
    main.show()
    qapp.processEvents()
    assert glass.applied == []
    # لكن نافذة أخرى عادية تُزوَّد فعلًا
    other = QDialog()
    other.show()
    qapp.processEvents()
    assert len(glass.applied) == 1


def test_apply_happens_once_per_window(qapp):
    glass = _FakeGlass()
    _observer(qapp, glass=glass)
    dlg = QDialog()
    dlg.show()
    qapp.processEvents()
    dlg.hide()
    qapp.processEvents()
    dlg.show()
    qapp.processEvents()
    assert len(glass.applied) == 1


def test_custom_stylesheet_is_respected(qapp):
    glass = _FakeGlass()
    _observer(qapp, glass=glass)
    w = QDialog()
    w.setStyleSheet("color: red;")
    w.show()
    qapp.processEvents()
    assert w.styleSheet() == "color: red;"
    assert w.property("frost_surface_applied") == "custom"
    assert glass.applied == []


def test_theme_refresh_reapplies_with_new_flags(qapp):
    ui = _FakeUI("frost_dark")
    glass = _FakeGlass()
    _observer(qapp, ui=ui, glass=glass)
    dlg = QDialog()
    dlg.show()
    qapp.processEvents()
    assert "|1]" in dlg.styleSheet()
    ui._theme = "frost"  # ثيم فاتح
    real = FrostSurfaceObserver(qapp, None, ui, glass)
    qapp.removeEventFilter(real)  # لا نريد تطبيقًا إضافيًا في هذا الاختبار
    real.refresh()
    assert len(glass.refreshed) == 1
    assert "|0]" in dlg.styleSheet()  # صار فاتحًا


def test_no_glass_mode_marks_unavailable(qapp):
    glass = _FakeGlass(mode="")
    _observer(qapp, glass=glass)
    dlg = QDialog()
    dlg.show()
    qapp.processEvents()
    assert dlg.styleSheet() == ""
    assert dlg.property("frost_surface_applied") == "unavailable"


def test_fail_safe_when_glass_backend_raises(qapp):
    glass = _FakeGlass()
    glass.fail = True
    _observer(qapp, glass=glass)
    dlg = QDialog()
    dlg.show()  # لا يجوز أن يرفع استثناءً
    qapp.processEvents()
    assert dlg.property("frost_surface_applied") == "unavailable"


def test_main_py_wires_observer():
    root = Path(__file__).resolve().parents[1]
    src = root / "main.py"
    if not src.exists():
        pytest.skip("main.py not found")
    text = src.read_text(encoding="utf-8")
    assert "from modules.ui.frost_surface_observer import FrostSurfaceObserver" in text
    assert "FrostSurfaceObserver(app, window, UI, _glass)" in text
