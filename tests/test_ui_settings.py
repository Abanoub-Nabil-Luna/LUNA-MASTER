"""Offscreen tests for typed settings and optimistic settings transactions."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLineEdit, QSlider, QSpinBox

from modules.ui.settings_ui import (
    SettingCategory, SettingKind, SettingSpec, SettingValidationError,
    SettingsConflictError, SettingsController, SettingsDraft, SettingsPageWidget,
    SettingsSchema, SettingsStore,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def make_schema():
    categories = (
        SettingCategory("appearance", "المظهر", "ألوان وواجهة"),
        SettingCategory("privacy", "الخصوصية", "حماية البيانات"),
        SettingCategory("advanced", "متقدم", "خيارات متقدمة"),
    )
    specs = (
        SettingSpec("theme", "السمة", "appearance", SettingKind.CHOICE, "dark", choices=(("dark", "داكن"), ("light", "فاتح"))),
        SettingSpec("animations", "الحركة", "appearance", SettingKind.BOOLEAN, True),
        SettingSpec("zoom", "حجم الواجهة", "appearance", SettingKind.RANGE, 100, minimum=75, maximum=150, step=5),
        SettingSpec("api_key", "مفتاح API", "privacy", SettingKind.PASSWORD, "", description="مفتاح خاص"),
        SettingSpec("telemetry", "بيانات الاستخدام", "privacy", SettingKind.BOOLEAN, False),
        SettingSpec("max_workers", "عدد المهام", "advanced", SettingKind.INTEGER, 4, minimum=1, maximum=16),
        SettingSpec("advanced_mode", "الوضع المتقدم", "advanced", SettingKind.BOOLEAN, False),
        SettingSpec(
            "experimental", "الخصائص التجريبية", "advanced", SettingKind.BOOLEAN,
            False, enabled_when=lambda values: values.get("advanced_mode", False),
            visible_when=lambda values: values.get("advanced_mode", False),
            metadata={"depends_on": ("advanced_mode",)},
        ),
    )
    return SettingsSchema(specs, categories)


def test_setting_spec_validates_identity_choices_and_sensitive_password():
    spec = SettingSpec("token", "Token", "privacy", SettingKind.PASSWORD, "")
    assert spec.sensitive is True
    with pytest.raises(ValueError):
        SettingSpec("", "Title", "privacy", SettingKind.TEXT, "")
    with pytest.raises(ValueError):
        SettingSpec("mode", "Mode", "general", SettingKind.CHOICE, "a", choices=(("a", "A"), ("a", "Again")))


def test_schema_builds_categories_and_validates_typed_values():
    schema = make_schema()
    assert schema.settings["theme"].default == "dark"
    assert {x.key for x in schema.by_category("appearance")} == {"animations", "theme", "zoom"}
    assert schema.validate_value("max_workers", "8", {}) == 8
    with pytest.raises(SettingValidationError):
        schema.validate_value("max_workers", 99, {})
    with pytest.raises(SettingValidationError):
        schema.validate_value("theme", "unknown", {})


def test_schema_rejects_unknown_dependencies():
    with pytest.raises(ValueError):
        SettingsSchema((
            SettingSpec("mode", "Mode", "advanced", SettingKind.BOOLEAN, False, metadata={"depends_on": ("missing",)}),
        ))


def test_store_initial_values_and_atomic_multi_key_updates():
    store = SettingsStore(make_schema(), {"theme": "light", "max_workers": 8})
    assert store.get("theme") == "light"
    revision = store.revision
    with pytest.raises(SettingValidationError):
        store.set_many({"theme": "dark", "max_workers": 99})
    assert store.get("theme") == "light"
    assert store.revision == revision
    store.set_many({"theme": "dark", "max_workers": 6})
    assert store.get("theme") == "dark"
    assert store.get("max_workers") == 6


def test_store_optimistic_revision_check_and_reset():
    store = SettingsStore(make_schema())
    revision = store.revision
    store.set("theme", "light")
    with pytest.raises(SettingsConflictError):
        store.set_many({"animations": False}, expected_revision=revision)
    store.reset(("theme",))
    assert store.get("theme") == "dark"


def test_store_observers_and_sensitive_snapshot_redaction():
    store = SettingsStore(make_schema())
    events = []
    token = store.subscribe(events.append)
    store.set("api_key", "private-token")
    assert events[0].changed_keys == ("api_key",)
    snapshot = store.snapshot()
    assert snapshot["values"]["api_key"] == "[REDACTED]"
    assert "private-token" not in repr(snapshot)
    assert store.snapshot(include_sensitive=True)["values"]["api_key"] == "private-token"
    assert store.unsubscribe(token) is True


def test_store_profile_export_excludes_sensitive_values_by_default():
    store = SettingsStore(make_schema(), {"api_key": "secret", "theme": "light"})
    profile = store.export_profile()
    assert profile["values"]["api_key"] == "[REDACTED]"
    restored = SettingsStore(make_schema())
    restored.import_profile(profile)
    assert restored.get("theme") == "light"
    assert restored.get("api_key") == ""


def test_settings_draft_tracks_changes_and_rolls_back():
    store = SettingsStore(make_schema())
    draft = SettingsDraft(store)
    draft.set("theme", "light")
    draft.set("animations", False)
    assert draft.dirty_keys() == ("animations", "theme")
    draft.rollback()
    assert draft.is_dirty() is False
    assert draft.get("theme") == "dark"


def test_settings_draft_detects_overlapping_concurrent_edits():
    store = SettingsStore(make_schema())
    draft = SettingsDraft(store)
    draft.set("theme", "light")
    store.set("theme", "dark")
    with pytest.raises(SettingsConflictError):
        draft.commit(merge_non_conflicting=True)


def test_settings_draft_can_merge_non_conflicting_external_changes():
    store = SettingsStore(make_schema())
    draft = SettingsDraft(store)
    draft.set("theme", "light")
    store.set("telemetry", True)
    revision = draft.commit(merge_non_conflicting=True)
    assert revision == store.revision
    assert store.get("theme") == "light"
    assert store.get("telemetry") is True


def test_settings_controller_emits_changes_and_commit_status():
    store = SettingsStore(make_schema())
    controller = SettingsController(store)
    changed, committed = [], []
    controller.changed.connect(lambda *args: changed.append(args))
    controller.committed.connect(committed.append)
    controller.set("animations", False)
    assert controller.commit() is True
    assert store.get("animations") is False
    assert committed == [store.revision]
    assert changed == [("animations", False)]


def test_settings_controller_reports_conflicts_without_losing_draft():
    store = SettingsStore(make_schema())
    controller = SettingsController(store)
    errors = []
    controller.failed.connect(errors.append)
    controller.set("theme", "light")
    store.set("theme", "dark")
    assert controller.commit() is False
    assert errors
    assert controller.draft.get("theme") == "light"


def test_settings_page_builds_categories_and_typed_editors(app):
    store = SettingsStore(make_schema())
    page = SettingsPageWidget(SettingsController(store))
    assert page.category_list.count() == 3
    assert isinstance(page.rows["animations"].editor, QCheckBox)
    assert isinstance(page.rows["theme"].editor, QComboBox)
    assert isinstance(page.rows["max_workers"].editor, QSpinBox)
    assert isinstance(page.rows["zoom"].editor, QSlider)
    assert isinstance(page.rows["api_key"].editor, QLineEdit)
    assert page.save_button.isEnabled() is False


def test_settings_page_edits_saves_and_updates_store(app):
    store = SettingsStore(make_schema())
    page = SettingsPageWidget(SettingsController(store))
    page.rows["animations"].editor.setChecked(False)
    assert page.controller.draft.is_dirty()
    assert page.save_button.isEnabled()
    page._save()
    assert store.get("animations") is False
    assert page.controller.draft.is_dirty() is False
    assert not page.save_button.isEnabled()


def test_settings_page_discard_restores_original_values(app):
    store = SettingsStore(make_schema())
    page = SettingsPageWidget(SettingsController(store))
    page.rows["theme"].editor.setCurrentIndex(1)
    assert page.controller.draft.get("theme") == "light"
    page._discard()
    assert page.rows["theme"].editor.currentData() == "dark"
    assert not page.controller.draft.is_dirty()


def test_settings_page_search_filters_rows_and_categories(app):
    page = SettingsPageWidget(SettingsController(SettingsStore(make_schema())))
    page.search.setText("مفتاح API")
    page.search.flush()
    assert page.category_list.currentItem().data(256) == "privacy"
    assert page.rows["api_key"].isHidden() is False
    assert page.rows["theme"].isHidden() is True


def test_settings_page_applies_conditional_visibility_and_enabled_state(app):
    page = SettingsPageWidget(SettingsController(SettingsStore(make_schema())))
    experimental = page.rows["experimental"]
    assert experimental.isHidden()
    page.rows["advanced_mode"].editor.setChecked(True)
    assert not experimental.isHidden()
    assert experimental.editor.isEnabled()


def test_external_setting_updates_rebase_untouched_fields(app):
    store = SettingsStore(make_schema())
    page = SettingsPageWidget(SettingsController(store))
    store.set("telemetry", True, source="external")
    assert page.rows["telemetry"].editor.isChecked()
    assert page.controller.draft.base_revision == store.revision
