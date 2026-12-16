"""Offscreen tests for VEIO's reusable interaction controls."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QWidget, QPushButton

from modules.ui.controls import (
    ActionButton, CopyableValue, DisclosureCard, EmptyState, ErrorState,
    FieldRow, FilterBar, InfoCard, ListRow, LoadingState, MetricCard,
    ProgressMeter, ResponsiveGrid, SearchField, SectionHeader,
    SegmentedControl, StatusBadge, ToggleChip,
)
from modules.ui.interaction_core import ActionPhase


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def test_action_button_busy_and_terminal_states_restore_original_label(app):
    button = ActionButton("حفظ", busy_text="جارٍ الحفظ", success_text="تم", reset_delay_ms=60000)
    assert button.text() == "حفظ"
    button.set_busy(True)
    assert button.phase() is ActionPhase.RUNNING
    assert button.text() == "جارٍ الحفظ"
    assert not button.isEnabled()
    button.set_phase(ActionPhase.SUCCEEDED)
    assert button.phase() is ActionPhase.SUCCEEDED
    assert button.text() == "تم"
    assert button.isEnabled()
    button.reset_state()
    assert button.text() == "حفظ"
    assert button.phase() is ActionPhase.IDLE


def test_action_button_preserves_initial_disabled_state(app):
    button = ActionButton("حفظ")
    button.setEnabled(False)
    button.set_phase(ActionPhase.RUNNING)
    button.reset_state()
    assert not button.isEnabled()


def test_toggle_chip_exposes_checked_state_and_signal(app):
    chip = ToggleChip("ذاكرة")
    changes = []
    chip.toggled_value.connect(changes.append)
    chip.setChecked(True)
    assert chip.isChecked()
    assert chip.property("selected") is True
    assert changes == [True]


def test_search_field_emits_immediate_submit_and_clear_events(app):
    field = SearchField("ابحث", delay_ms=60000)
    submitted, cleared, changed = [], [], []
    field.submitted.connect(submitted.append)
    field.cleared.connect(lambda: cleared.append(True))
    field.query_changed.connect(changed.append)
    field.setText("مشروع")
    field.flush()
    assert changed == ["مشروع"]
    field._submit()
    assert submitted == ["مشروع"]
    field.clear()
    assert changed[-1] == ""
    assert cleared == [True]
    field.setText("query")
    field.input.clear()
    assert cleared == [True, True]


def test_filter_bar_supports_single_selection_and_rejects_unknown_keys(app):
    bar = FilterBar((("all", "الكل"), ("active", "نشط"), ("paused", "متوقف")), exclusive=True)
    events = []
    bar.selection_changed.connect(events.append)
    bar.set_selected(("active",))
    assert bar.selected() == ("active",)
    bar.set_selected(("paused",))
    assert bar.selected() == ("paused",)
    assert events[-1] == ("paused",)
    with pytest.raises(ValueError):
        bar.set_selected(("all", "active"))
    with pytest.raises(KeyError):
        bar.set_selected(("missing",))
    with pytest.raises(KeyError):
        FilterBar((("all", "الكل"),), selected=("missing",))
    with pytest.raises(ValueError):
        FilterBar((("all", "الكل"), ("active", "نشط")), exclusive=True, selected=("all", "active"))


def test_multi_select_filter_bar_keeps_independent_choices(app):
    bar = FilterBar((("files", "ملفات"), ("images", "صور")))
    bar.set_selected(("files", "images"))
    assert set(bar.selected()) == {"files", "images"}
    bar.clear()
    assert bar.selected() == ()


def test_status_badge_updates_semantic_state_and_label(app):
    badge = StatusBadge("جاهز", status="success")
    assert badge.property("status") == "success"
    badge.set_status("warning", "يحتاج مراجعة")
    assert badge.text() == "يحتاج مراجعة"
    assert badge.property("status") == "warning"


def test_section_header_hides_empty_subtitle_and_updates_content(app):
    header = SectionHeader("المشاريع")
    assert not header.subtitle_label.isVisible()
    header.set_subtitle("كل مساحات العمل")
    assert header.subtitle_label.text() == "كل مساحات العمل"
    header.set_title("مشاريعي")
    assert header.title_label.text() == "مشاريعي"


def test_empty_state_action_is_connected_once(app):
    state = EmptyState("لا توجد مشاريع", "أنشئ أول مشروع", action_text="إنشاء")
    events = []
    state.action_requested.connect(lambda: events.append(True))
    state.action_button.click()
    assert events == [True]


def test_error_state_retry_signal_is_independent_from_empty_action(app):
    state = ErrorState(message="الاتصال غير متاح", error_code="network")
    retries = []
    state.retry_requested.connect(lambda: retries.append(True))
    state.action_button.click()
    assert retries == [True]
    state.set_error("حاول مرة أخرى", code="timeout")
    assert state.error_code == "timeout"
    assert state.message_label.text() == "حاول مرة أخرى"


def test_loading_state_switches_between_indeterminate_and_determinate(app):
    state = LoadingState("تحميل")
    assert state.progress.minimum() == 0
    assert state.progress.maximum() == 0
    state.set_progress(3, 10, "3 ملفات")
    assert state.progress.maximum() == 10
    assert state.progress.value() == 3
    assert state.label.text() == "3 ملفات"


def test_metric_card_updates_value_detail_and_trend(app):
    card = MetricCard("المهام", 12, detail="قيد التنفيذ")
    card.set_value(15, "تم إنجاز 3", "positive")
    assert card.value_label.text() == "15"
    assert card.detail_label.text() == "تم إنجاز 3"
    assert card.property("trend") == "positive"


def test_info_card_updates_body_without_replacing_footer(app):
    footer = QPushButton("إجراء")
    card = InfoCard("المزامنة", "آخر تحديث منذ دقيقة", footer=footer)
    card.set_body("تمت المزامنة")
    assert card.body_label.text() == "تمت المزامنة"
    assert footer.parent() is card


def test_list_row_supports_keyboard_activation_and_checkbox_state(app):
    row = ListRow("ملف", "تقرير", checkable=True)
    activations, checks = [], []
    row.activated.connect(lambda: activations.append(True))
    row.checked_changed.connect(checks.append)
    row.check.setChecked(True)
    assert row.property("selected") is True
    assert checks == [True]
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtCore import QEvent, Qt
    row.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
    assert activations == [True]


def test_segmented_control_has_one_stable_selection(app):
    control = SegmentedControl((("grid", "شبكة"), ("list", "قائمة")), selected="grid")
    changes = []
    control.selection_changed.connect(changes.append)
    control.set_selected("list")
    assert control.selected() == "list"
    assert control._buttons["list"].isChecked()
    assert not control._buttons["grid"].isChecked()
    assert changes == ["list"]
    with pytest.raises(KeyError):
        control.set_selected("missing")


def test_progress_meter_reports_clamped_counts_and_cancel(app):
    meter = ProgressMeter("تنزيل")
    events = []
    meter.cancel_requested.connect(lambda: events.append(True))
    meter.set_progress(15, 10, "اكتمل")
    assert meter.progress.value() == 10
    assert "10 / 10" in meter.detail_label.text()
    meter.cancel_button.click()
    assert events == [True]


def test_copyable_value_masks_display_but_copies_the_original(app):
    value = CopyableValue("private-token", mask=True)
    copied = []
    value.copied.connect(copied.append)
    assert value.value_label.text() == "•" * len("private-token")
    value._copy()
    assert copied == ["private-token"]
    value.set_masked(False)
    assert value.value_label.text() == "private-token"


def test_disclosure_card_tracks_expanded_state(app):
    content = QLabel("تفاصيل")
    card = DisclosureCard("التفاصيل", content)
    events = []
    card.expanded_changed.connect(events.append)
    assert card.expanded() is False
    card.set_expanded(True)
    assert card.expanded() is True
    assert not card.body.isHidden()
    assert events == [True]


def test_field_row_announces_validation_without_losing_hint(app):
    field = QWidget()
    row = FieldRow("البريد", field, hint="أدخل بريدك", required=True)
    row.set_error("صيغة غير صحيحة")
    assert not row.error_label.isHidden()
    assert field.property("invalid") is True
    assert "أدخل بريدك" in field.accessibleDescription()
    assert "صيغة غير صحيحة" in field.accessibleDescription()
    row.set_error("")
    assert not row.error_label.isVisible()


def test_responsive_grid_reflows_and_clears_without_orphaned_layout_items(app):
    grid = ResponsiveGrid(min_cell_width=100, spacing=0, max_columns=3)
    grid.resize(330, 240)
    items = [QLabel(str(index)) for index in range(4)]
    for item in items:
        grid.add_item(item)
    grid.show()
    app.processEvents()
    assert grid.columns() >= 1
    assert grid._grid.count() == 4
    grid.clear_items()
    assert grid._grid.count() == 0
    assert grid._items == []
    grid.add_item(QLabel("again"))
    assert grid._grid.count() == 1


def test_responsive_grid_remove_item_is_idempotent(app):
    grid = ResponsiveGrid()
    item = QLabel("one")
    grid.add_item(item)
    assert grid.remove_item(item) is True
    assert grid.remove_item(item) is False


def test_duplicate_filter_and_segment_ids_are_rejected(app):
    with pytest.raises(ValueError):
        FilterBar((("same", "أ"), ("same", "ب")))
    with pytest.raises(ValueError):
        SegmentedControl((("same", "أ"), ("same", "ب")))


def test_accessibility_contracts_are_applied_to_interactive_controls(app):
    button = ActionButton("إرسال")
    search = SearchField("ابحث")
    chip = ToggleChip("تفعيل")
    assert button.accessibleName()
    assert search.input.accessibleName()
    assert chip.accessibleName()
