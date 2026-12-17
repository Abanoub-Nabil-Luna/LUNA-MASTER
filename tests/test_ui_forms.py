"""Offscreen tests for declarative forms and multi-step workflows."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLineEdit, QPlainTextEdit, QSpinBox

from modules.ui.forms import (
    DynamicFormWidget, FormController, FormDefinition, FormDialog, FormDraft,
    FormFieldSpec, FormKind, FormSectionSpec, FormWizard, FormWidgetFactory,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def basic_definition():
    return FormDefinition((
        FormFieldSpec("name", "اسم المشروع", required=True, max_length=80),
        FormFieldSpec("description", "الوصف", kind=FormKind.MULTILINE, max_length=300),
        FormFieldSpec("private_key", "مفتاح خاص", kind=FormKind.PASSWORD, default="secret"),
    ))


def test_form_definition_builds_default_section_and_field_schema():
    definition = basic_definition()
    assert definition.field_order() == ("name", "description", "private_key")
    assert definition.defaults()["name"] == ""
    assert definition.sections[0].section_id == "general"


def test_form_definition_requires_every_field_in_exactly_one_section():
    fields = (FormFieldSpec("name", "Name"), FormFieldSpec("email", "Email"))
    with pytest.raises(ValueError):
        FormDefinition(fields, (FormSectionSpec("one", "One", ("name",)),))
    with pytest.raises(ValueError):
        FormDefinition(fields, (FormSectionSpec("one", "One", ("name", "name", "email")),))


def test_form_definition_rejects_unknown_and_cyclic_dependencies():
    with pytest.raises(ValueError):
        FormDefinition((FormFieldSpec("a", "A", depends_on=("missing",)),))
    with pytest.raises(ValueError):
        FormDefinition((
            FormFieldSpec("a", "A", depends_on=("b",)),
            FormFieldSpec("b", "B", depends_on=("a",)),
        ))


def test_form_definition_dynamic_visibility_skips_hidden_required_fields():
    definition = FormDefinition((
        FormFieldSpec("kind", "النوع", kind=FormKind.CHOICE, default="basic", choices=(("basic", "أساسي"), ("custom", "مخصص"))),
        FormFieldSpec("custom_name", "اسم مخصص", required=True, visible_when=lambda values: values.get("kind") == "custom", depends_on=("kind",)),
    ))
    normalized, issues = definition.validate({"kind": "basic", "custom_name": ""})
    assert issues == []
    assert normalized["custom_name"] == ""
    assert definition.visible({"kind": "custom"}) == ("kind", "custom_name")
    assert definition.validate({"kind": "custom", "custom_name": ""})[1][0].field == "custom_name"


def test_form_definition_validates_email_and_http_url_kinds():
    definition = FormDefinition((
        FormFieldSpec("email", "البريد", kind=FormKind.EMAIL),
        FormFieldSpec("url", "الرابط", kind=FormKind.URL),
    ))
    assert definition.validate({"email": "not-an-email", "url": "javascript:alert(1)"})[1]
    assert definition.validate({"email": "person@example.com", "url": "https://example.com"})[1] == []


def test_form_draft_tracks_dirty_touched_and_commit_state():
    draft = FormDraft(basic_definition(), {"name": "VEIO"})
    assert draft.is_dirty() is False
    draft.update("name", "VEIO Desktop")
    draft.update("description", "Workspace")
    assert draft.is_dirty()
    assert draft.dirty_fields() == ("name", "description")
    assert draft.touched_fields() == ("name", "description")
    draft.commit()
    assert draft.is_dirty() is False


def test_form_draft_redacts_sensitive_fields_from_diagnostics():
    draft = FormDraft(basic_definition(), {"name": "VEIO", "private_key": "private-value"})
    snapshot = draft.snapshot()
    assert snapshot["values"]["private_key"] == "[REDACTED]"
    assert "private-value" not in repr(snapshot)
    assert draft.snapshot(include_sensitive=True)["values"]["private_key"] == "private-value"


def test_form_draft_reset_merges_defaults_and_rejects_unknown_strict_values():
    definition = FormDefinition((FormFieldSpec("name", "Name"),), strict_unknown=True)
    draft = FormDraft(definition, {"name": "VEIO"})
    draft.reset({})
    assert draft.values() == {"name": ""}
    with pytest.raises(ValueError):
        draft.reset({"unknown": "x"})


def test_form_controller_updates_validates_submits_and_resets():
    controller = FormController(basic_definition())
    changes, submitted = [], []
    controller.field_changed.connect(lambda *args: changes.append(args))
    controller.submitted.connect(submitted.append)
    controller.update("name", "VEIO")
    assert controller.validate() == []
    assert controller.submit() is True
    assert submitted[0]["name"] == "VEIO"
    assert controller.draft.is_dirty() is False
    controller.update("name", "")
    assert controller.submit() is False
    controller.reset({"name": "Restored"})
    assert controller.values()["name"] == "Restored"
    assert changes


def test_form_widget_factory_creates_and_reads_common_editor_types(app):
    cases = (
        (FormFieldSpec("text", "Text", default="abc"), QLineEdit, "abc"),
        (FormFieldSpec("body", "Body", kind=FormKind.MULTILINE, default="line"), QPlainTextEdit, "line"),
        (FormFieldSpec("enabled", "Enabled", kind=FormKind.BOOLEAN, default=True), QCheckBox, True),
        (FormFieldSpec("count", "Count", kind=FormKind.INTEGER, default=5), QSpinBox, 5),
    )
    for spec, expected_type, expected_value in cases:
        widget = FormWidgetFactory.create(spec)
        assert isinstance(widget, expected_type)
        assert FormWidgetFactory.read(widget, spec) == expected_value


def test_form_widget_factory_creates_choice_and_password_fields(app):
    choice = FormFieldSpec("mode", "Mode", kind=FormKind.CHOICE, default="b", choices=(("a", "A"), ("b", "B")))
    combo = FormWidgetFactory.create(choice)
    assert isinstance(combo, QComboBox)
    assert FormWidgetFactory.read(combo, choice) == "b"
    password = FormWidgetFactory.create(FormFieldSpec("secret", "Secret", kind=FormKind.PASSWORD))
    assert password.echoMode() == QLineEdit.EchoMode.Password


def test_dynamic_form_widget_binds_fields_and_validates_live(app):
    form = DynamicFormWidget(basic_definition())
    name = form.field_widget("name")
    assert isinstance(name, QLineEdit)
    validity = []
    form.validity_changed.connect(lambda *args: validity.append(args))
    name.setText("VEIO")
    assert form.values()["name"] == "VEIO"
    assert form.validate() == []
    assert form.submit() is True
    assert not form.is_dirty()
    assert validity


def test_dynamic_form_widget_shows_conditional_fields_and_skips_hidden_values(app):
    definition = FormDefinition((
        FormFieldSpec("kind", "النوع", kind=FormKind.CHOICE, default="basic", choices=(("basic", "أساسي"), ("custom", "مخصص"))),
        FormFieldSpec("custom_name", "اسم مخصص", required=True, visible_when=lambda values: values.get("kind") == "custom", depends_on=("kind",)),
    ))
    form = DynamicFormWidget(definition)
    assert form.rows["custom_name"].isHidden()
    combo = form.field_widget("kind")
    combo.setCurrentIndex(combo.findData("custom"))
    assert not form.rows["custom_name"].isHidden()
    assert form.validate()[0].field == "custom_name"
    form.field_widget("custom_name").setText("مساحة العمل")
    assert form.validate() == []


def test_dynamic_form_widget_can_render_a_validated_subset(app):
    definition = basic_definition()
    form = DynamicFormWidget(definition, initial={"name": "VEIO"}, visible_fields=("name",))
    assert set(form.fields) == {"name"}
    assert form.validate() == []
    with pytest.raises(KeyError):
        DynamicFormWidget(definition, visible_fields=("missing",))


def test_dynamic_form_widget_reset_does_not_mark_fields_dirty(app):
    form = DynamicFormWidget(basic_definition())
    form.field_widget("name").setText("Changed")
    assert form.is_dirty()
    form.reset({"name": "VEIO"})
    assert form.field_widget("name").text() == "VEIO"
    assert not form.is_dirty()


def test_form_dialog_requires_valid_data_before_accepting(app):
    dialog = FormDialog("مشروع جديد", basic_definition())
    accepted = []
    dialog.values_accepted.connect(accepted.append)
    dialog._submit()
    assert dialog.error_label.text()
    dialog.form.field_widget("name").setText("VEIO")
    dialog._submit()
    assert accepted[0]["name"] == "VEIO"


def test_form_wizard_validates_each_step_and_carries_values_forward(app):
    first = FormDefinition((FormFieldSpec("name", "الاسم", required=True),))
    second = FormDefinition((FormFieldSpec("description", "الوصف", kind=FormKind.MULTILINE, required=True),))
    wizard = FormWizard("إنشاء مساحة", (("الأساسيات", first), ("التفاصيل", second)))
    events = []
    wizard.step_changed.connect(lambda *args: events.append(args))
    assert wizard.next_step() is False
    wizard.current_form().field_widget("name").setText("VEIO")
    assert wizard.next_step() is True
    assert wizard.current_form().value("name") is None
    wizard.current_form().field_widget("description").setPlainText("مساحة عمل")
    assert wizard.next_step() is True
    assert events == [(0, 1)]


def test_form_wizard_restores_previous_step_values(app):
    first = FormDefinition((FormFieldSpec("name", "الاسم", required=True),))
    second = FormDefinition((FormFieldSpec("description", "الوصف", kind=FormKind.MULTILINE),))
    wizard = FormWizard("إنشاء مساحة", (("الأساسيات", first), ("التفاصيل", second)))
    wizard.current_form().field_widget("name").setText("VEIO")
    wizard.next_step()
    wizard.current_form().field_widget("description").setPlainText("تفاصيل")
    wizard.previous_step()
    assert wizard.current_form().field_widget("name").text() == "VEIO"
