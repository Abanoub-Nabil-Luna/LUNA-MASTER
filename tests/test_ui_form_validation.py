"""Headless tests for shared UI form validation and bindings."""
from __future__ import annotations

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from modules.ui.form_validation import (
    FieldRule,
    FormSchema,
    FormState,
    bind_combo_field,
    bind_text_field,
    validate_http_url,
)


def project_schema():
    return FormSchema({
        "name": FieldRule(required=True, min_length=2, max_length=120, label="اسم المشروع"),
        "description": FieldRule(max_length=500, label="الوصف"),
        "status": FieldRule(required=True, choices=("active", "paused", "archived"), label="الحالة"),
    })


def test_schema_normalizes_and_validates_multiple_fields():
    schema = project_schema()
    values, issues = schema.validate({
        "name": "  VEIO  ",
        "description": "  Desktop assistant  ",
        "status": "active",
    })
    assert values == {
        "name": "VEIO",
        "description": "Desktop assistant",
        "status": "active",
    }
    assert issues == []


def test_required_length_and_choice_errors_are_specific():
    schema = project_schema()
    _values, issues = schema.validate({"name": " ", "description": "", "status": "running"})
    assert {(item.field, item.code) for item in issues} == {
        ("name", "required"),
        ("status", "invalid_choice"),
    }


def test_field_length_and_pattern_rules_are_enforced():
    schema = FormSchema({
        "slug": FieldRule(required=True, min_length=3, max_length=12, pattern=r"[a-z0-9-]+"),
    })
    assert schema.validate_field("slug", "ab").issues[0].code == "too_short"
    assert schema.validate_field("slug", "bad value").issues[0].code == "invalid_format"
    assert schema.validate_field("slug", "x" * 13).issues[0].code == "too_long"


def test_custom_validator_failure_is_reported_without_raising():
    def reject_reserved(value):
        if value.casefold() == "admin":
            return "الاسم محجوز."
        return None

    schema = FormSchema({"name": FieldRule(required=True, validator=reject_reserved)})
    result = schema.validate_field("name", "admin")
    assert not result.valid
    assert result.issues[0].code == "custom"
    assert result.issues[0].message == "الاسم محجوز."


def test_custom_validator_exception_degrades_to_safe_validation_issue():
    def broken(_value):
        raise RuntimeError("private exception details")

    schema = FormSchema({"field": FieldRule(validator=broken)})
    issue = schema.validate_field("field", "value").issues[0]
    assert issue.code == "custom"
    assert "private exception details" not in issue.message


def test_strict_schema_rejects_unknown_fields():
    schema = FormSchema({"name": FieldRule()}, strict_unknown=True)
    _values, issues = schema.validate({"name": "VEIO", "unexpected": "secret"})
    assert len(issues) == 1
    assert issues[0].field == "unexpected"
    assert issues[0].code == "unknown_field"


def test_form_state_tracks_touched_dirty_revisions_and_submit_validity():
    state = FormState(project_schema(), {"name": "VEIO", "description": "", "status": "active"})
    assert state.can_submit is True
    assert state.revision == 0
    state.update("name", "New VEIO")
    assert state.is_touched("name")
    assert state.is_dirty("name")
    assert state.revision == 1
    assert state.can_submit is True
    state.update("name", "")
    assert state.can_submit is False
    issues = state.validate_all()
    assert state.submitted is True
    assert any(issue.field == "name" and issue.code == "required" for issue in issues)
    assert state.first_issue().field == "name"


def test_form_state_reset_restores_initial_values_and_clears_errors():
    state = FormState(project_schema(), {"name": "VEIO", "status": "active"})
    state.update("name", "")
    state.validate_all()
    state.reset()
    assert state.value("name") == "VEIO"
    assert state.valid is True
    assert state.submitted is False
    assert state.issues() == ()


def test_form_diagnostic_snapshot_hides_user_values_by_default():
    state = FormState(project_schema(), {"name": "private project", "status": "active"})
    snapshot = state.snapshot()
    assert "values" not in snapshot
    assert "private project" not in repr(snapshot)
    assert state.snapshot(include_values=True)["values"]["name"] == "private project"


class FakeSignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, callback):
        self.callbacks.append(callback)

    def emit(self, *args):
        for callback in list(self.callbacks):
            callback(*args)


class FakeField:
    def __init__(self, value=""):
        self.value = value
        self.textChanged = FakeSignal()
        self.currentIndexChanged = FakeSignal()
        self.properties = {}
        self.description = ""

    def setProperty(self, name, value):
        self.properties[name] = value

    def setAccessibleDescription(self, value):
        self.description = value

    def accessibleDescription(self):
        return self.description

    def style(self):
        return self

    def unpolish(self, _widget):
        pass

    def polish(self, _widget):
        pass

    def toPlainText(self):
        return self.value


class FakeErrorLabel:
    def __init__(self):
        self.value = ""
        self.visible = False

    def setText(self, value):
        self.value = value

    def setVisible(self, value):
        self.visible = bool(value)


def test_text_field_binding_updates_state_and_inline_error():
    state = FormState(FormSchema({"name": FieldRule(required=True)}))
    widget = FakeField()
    widget.setAccessibleDescription("اسم المشروع المستخدم في مساحة العمل")
    error = FakeErrorLabel()
    binding = bind_text_field(widget, state, "name", error)
    widget.value = ""
    widget.textChanged.emit("")
    assert widget.properties["invalid"] is True
    assert error.visible is True
    assert "مطلوب" in error.value
    widget.value = "VEIO"
    widget.textChanged.emit("VEIO")
    assert widget.properties["invalid"] is False
    assert error.visible is False
    assert widget.description == "اسم المشروع المستخدم في مساحة العمل"
    assert state.value("name") == "VEIO"
    assert binding.signal is widget.textChanged


def test_plain_text_binding_reads_editor_content_only_for_validation_not_diagnostics():
    state = FormState(FormSchema({"notes": FieldRule(max_length=10)}))
    widget = FakeField("private")
    bind_text_field(widget, state, "notes")
    widget.value = "secret note"
    widget.textChanged.emit()
    assert state.issues("notes")[0].code == "too_long"
    assert "secret note" not in repr(state.snapshot())


def test_combo_binding_uses_current_data_not_display_text():
    class FakeCombo(FakeField):
        def currentData(self):
            return "archived"

        def currentText(self):
            return "مؤرشف"

    state = FormState(FormSchema({
        "status": FieldRule(required=True, choices=("active", "paused", "archived"))
    }))
    combo = FakeCombo()
    bind_combo_field(combo, state, "status")
    combo.currentIndexChanged.emit(2)
    assert state.value("status") == "archived"
    assert state.issues("status") == ()


def test_bindings_reject_missing_signal_contracts():
    state = FormState(FormSchema({"name": FieldRule()}))
    with pytest.raises(TypeError):
        bind_text_field(object(), state, "name")
    with pytest.raises(TypeError):
        bind_combo_field(object(), state, "name")



def test_new_project_dialog_uses_shared_form_state_and_live_field_bindings():
    source = (ROOT / "modules" / "ui" / "projects_workspace_page.py").read_text(encoding="utf-8")
    assert "from .form_validation import FieldRule, FormSchema, FormState, bind_text_field" in source
    assert 'bind_text_field(self.name, self._form_state, "name")' in source
    assert 'bind_text_field(self.description, self._form_state, "description")' in source
    assert 'bind_text_field(self.tags, self._form_state, "tags")' in source
    assert "issues = self._form_state.validate_all()" in source



def test_unsubmitted_required_fields_still_make_form_invalid():
    state = FormState(FormSchema({"name": FieldRule(required=True)}))
    assert state.valid is False
    assert state.can_submit is False
    snapshot = state.snapshot()
    assert snapshot["valid"] is False
    assert snapshot["issues"][0]["code"] == "required"



def test_form_schema_rules_cannot_be_mutated_after_creation():
    schema = project_schema()
    with pytest.raises(TypeError):
        schema.fields["name"] = FieldRule()



def test_normalizer_failure_becomes_a_validation_issue():
    def broken(_value):
        raise RuntimeError("private normalizer details")

    schema = FormSchema({"field": FieldRule(normalizer=broken)})
    result = schema.validate_field("field", "value")
    assert result.issues[0].code == "normalization_failed"
    assert "private normalizer details" not in result.issues[0].message



def test_project_detail_uses_separate_link_validation_state():
    source = (ROOT / "modules" / "ui" / "projects_workspace_page.py").read_text(encoding="utf-8")
    assert "validate_http_url" in source
    assert 'validator=validate_http_url' in source
    assert 'self._link_state = FormState(FormSchema({' in source
    assert 'self._link_binding = bind_text_field(self.f_link, self._link_state, "link")' in source
    assert 'self._link_state.validate_field("link")' in source



@pytest.mark.parametrize(
    ("url", "valid"),
    [
        ("https://example.com/path", True),
        ("http://localhost:8080", True),
        ("ftp://example.com/file", False),
        ("javascript:alert(1)", False),
        ("https://user:password@example.com", False),
        ("https://example.com:invalid", False),
        ("https://example.com/path with spaces", False),
        ("", False),
    ],
)
def test_safe_http_url_validator(url, valid):
    assert (validate_http_url(url) is None) is valid



def test_project_detail_save_validates_all_editable_fields_and_status():
    source = (ROOT / "modules" / "ui" / "projects_workspace_page.py").read_text(encoding="utf-8")
    assert '"instructions": FieldRule(max_length=4000' in source
    assert '"status": FieldRule(required=True, choices=' in source
    assert 'bind_combo_field(self.f_status, self._detail_form_state, "status")' in source
    assert "issues = self._detail_form_state.validate_all()" in source
    assert 'self._link_state.validate_field("link")' in source
