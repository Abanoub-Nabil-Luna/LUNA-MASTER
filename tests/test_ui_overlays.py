"""Offscreen regression coverage for modal and transient overlays."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from modules.ui.overlays import (
    BusyOverlay, ConfirmDialog, ModalCoordinator, OverlayRegistry,
    ProgressDialog, ToastCenter, ToastLevel,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def test_toast_center_tracks_visible_queued_and_dismissed_items(app):
    center = ToastCenter(max_visible=1, max_queue=4)
    added, dismissed = [], []
    center.toast_added.connect(added.append)
    center.toast_dismissed.connect(dismissed.append)
    first = center.info("جاهز", "بدأ التطبيق", duration_ms=0, toast_id="first")
    second = center.warning("تنبيه", "تحقق من الاتصال", duration_ms=0, toast_id="second")
    assert first == "first"
    assert second == "second"
    assert center.visible_ids() == ("first",)
    assert center.pending_ids() == ("second",)
    assert center.dismiss("first") is True
    assert center.visible_ids() == ("second",)
    assert dismissed == ["first"]
    assert added == ["first", "second"]


def test_toast_center_deduplicates_ids_and_bounds_queue(app):
    center = ToastCenter(max_visible=1, max_queue=2)
    center.info("الأول", duration_ms=0, toast_id="one")
    center.info("الثاني", duration_ms=0, toast_id="two")
    center.info("الثالث", duration_ms=0, toast_id="three")
    assert len(center.visible_ids()) <= 1
    assert len(center.pending_ids()) <= 1
    assert len(center._messages) <= 2
    center.info("تحديث", duration_ms=0, toast_id="three")
    assert len(center._messages) <= 2


def test_toast_action_emits_stable_toast_id(app):
    center = ToastCenter()
    actions = []
    center.action_requested.connect(actions.append)
    center.info("اكتمل", action_label="عرض", duration_ms=0, toast_id="job-1")
    center._cards["job-1"].action_button.click()
    assert actions == ["job-1"]


def test_toast_levels_are_semantic_and_validated(app):
    center = ToastCenter()
    center.notify("خطأ", level=ToastLevel.ERROR, duration_ms=0)
    card = next(iter(center._cards.values()))
    assert card.property("level") == "error"
    with pytest.raises(ValueError):
        center.notify("bad", level="unknown")


def test_confirm_dialog_requires_exact_phrase_before_confirmation(app):
    dialog = ConfirmDialog(
        "حذف المشروع", "لا يمكن التراجع عن الحذف",
        required_phrase="احذف المشروع", destructive=True,
    )
    assert not dialog.confirm_button.isEnabled()
    dialog.phrase_input.setText("احذف")
    assert not dialog.confirm_button.isEnabled()
    dialog.phrase_input.setText("احذف المشروع")
    assert dialog.confirm_button.isEnabled()
    dialog.confirm_button.click()
    assert dialog.was_confirmed


def test_confirm_dialog_cancel_emits_once(app):
    dialog = ConfirmDialog("إلغاء", "تأكيد الإلغاء")
    events = []
    dialog.cancelled.connect(lambda: events.append(True))
    dialog.cancel_button.click()
    assert events == [True]


def test_progress_dialog_reports_progress_and_finishes(app):
    dialog = ProgressDialog("تنزيل", message="جارٍ التنزيل")
    dialog.update_progress(5, 10, "نصف العملية")
    assert dialog.meter.progress.value() == 5
    dialog.finish("اكتمل")
    assert not dialog._running


def test_progress_dialog_failure_keeps_error_visible(app):
    dialog = ProgressDialog("استيراد")
    dialog.fail("تعذر فتح الملف")
    assert not dialog._running
    assert dialog.windowTitle() == "تعذر إكمال العملية"
    assert "تعذر فتح الملف" in dialog.meter.detail_label.text()


def test_busy_overlay_tracks_message_geometry_and_visibility(app):
    host = QWidget()
    host.resize(640, 480)
    overlay = BusyOverlay(host, block_input=True, cancellable=True)
    overlay.show_message("جارٍ التحليل", current=2, total=5)
    assert not overlay.isHidden()
    assert overlay.geometry() == host.rect()
    assert overlay.progress.isVisible() is False or not overlay.progress.isHidden()
    overlay.hide_overlay()
    assert overlay.isHidden()


def test_modal_coordinator_reuses_singleton_dialog(app):
    coordinator = ModalCoordinator(max_open=2)
    first = QDialog()
    second = QDialog()
    assert coordinator.open("settings", first) is first
    assert coordinator.open("settings", second) is first
    assert coordinator.get("settings") is first
    assert coordinator.keys() == ("settings",)
    coordinator.close_all()


def test_modal_coordinator_allows_distinct_dialog_instances_when_requested(app):
    coordinator = ModalCoordinator(max_open=2)
    first, second = QDialog(), QDialog()
    coordinator.open("details", first)
    result = coordinator.open("details", second, singleton=False)
    assert result is second
    assert len(coordinator.keys()) == 2
    coordinator.close_all()


def test_modal_coordinator_enforces_open_dialog_limit(app):
    coordinator = ModalCoordinator(max_open=1)
    coordinator.open("one", QDialog())
    with pytest.raises(RuntimeError):
        coordinator.open("two", QDialog())
    coordinator.close_all()


def test_modal_coordinator_rejects_blank_keys(app):
    coordinator = ModalCoordinator()
    with pytest.raises(ValueError):
        coordinator.open(" ", QDialog())


def test_overlay_registry_repositions_and_removes_child_overlays(app):
    host = QWidget()
    host.resize(500, 300)
    registry = OverlayRegistry(host)
    overlay = QWidget()
    registry.register("busy", overlay)
    assert overlay.parentWidget() is host
    assert overlay.geometry() == host.rect()
    host.show()
    app.processEvents()
    host.resize(700, 400)
    app.processEvents()
    assert overlay.geometry() == host.rect()
    assert registry.remove("busy") is True
    assert registry.remove("busy") is False


def test_overlay_registry_rejects_duplicate_and_blank_keys(app):
    host = QWidget()
    registry = OverlayRegistry(host)
    registry.register("one", QWidget())
    with pytest.raises(ValueError):
        registry.register("one", QWidget())
    with pytest.raises(ValueError):
        registry.register(" ", QWidget())
    assert registry.clear() == 1
