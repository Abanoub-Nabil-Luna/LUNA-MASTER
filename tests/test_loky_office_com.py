# -*- coding: utf-8 -*-
"""Tests for the injected Windows Office COM bridge."""
from __future__ import annotations

import pytest

from modules.core.integrations.loky_office_com import (
    OfficeAutomationError,
    WindowsOfficeBridge,
)


class FakeCollection:
    def __init__(self, items):
        self._items = list(items)
        self.Count = len(self._items)

    def Item(self, index):
        return self._items[index - 1]


class FakeWordRange:
    def __init__(self, text):
        self.Text = text
        self.End = len(text)
        self.added = []

    def InsertAfter(self, text):
        self.added.append(text)


class FakeWordDocument:
    def __init__(self, name, text):
        self.Name = name
        self.Content = FakeWordRange(text)
        self.Saved = False

    def Range(self, start, end):
        return type("Range", (), {"Text": self.Content.Text[start:end]})()

    def Save(self):
        self.Saved = True


class FakeExcelRange:
    def __init__(self, values=None):
        self.Value = values


class FakeExcelSheet:
    def __init__(self, name):
        self.Name = name
        self.UsedRange = type("Used", (), {
            "Row": 1, "Column": 1,
            "Rows": type("Rows", (), {"Count": 2})(),
            "Columns": type("Columns", (), {"Count": 2})(),
        })()
        self.cells = {}

    def Cells(self, row, column):
        return (row, column)

    def Range(self, *args):
        if len(args) == 1:
            address = args[0]
            return self._range(address)
        start, end = args
        values = ((self.cells.get((1, 1), "A"), self.cells.get((1, 2), "B")),
                  (self.cells.get((2, 1), 1), self.cells.get((2, 2), 2)))
        return FakeExcelRange(values)

    def _range(self, address):
        sheet = self
        class Writable:
            @property
            def Value(self):
                return sheet.cells.get(address)

            @Value.setter
            def Value(self, value):
                sheet.cells[address] = value
        return Writable()


def make_bridge(apps, seen=None, denied=False):
    actions = seen if seen is not None else []
    def authorize(permission, tool_name, description):
        actions.append((permission, tool_name, description))
        if denied:
            raise PermissionError("central approval denied")
    return WindowsOfficeBridge(
        authorize=authorize,
        app_factory=lambda prog_id: apps[prog_id],
    ), actions


def test_list_open_documents_uses_active_application_only():
    document = FakeWordDocument("Plan.docx", "private text")
    bridge, seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection([document])})()
    })
    result = bridge.list_open_documents("word")
    assert result["documents"] == [{"name": "Plan.docx"}]
    assert seen[0][0] == "privacy_read"
    assert "private text" not in repr(result)


def test_read_word_is_bounded_and_redacts_secret_values():
    secret = "api_key=sk-abcdefghijklmnop123456"
    document = FakeWordDocument("Plan.docx", "Public\n" + secret + "\n" + ("x" * 2000))
    bridge, seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection([document])})()
    })
    result = bridge.read_open_document("word", "Plan.docx", max_chars=120)
    assert len(result["content"]) <= 120
    assert "sk-abcdefghijklmnop123456" not in result["content"]
    assert seen[0][0] == "privacy_read"


def test_append_word_text_requires_central_write_authorization():
    document = FakeWordDocument("Plan.docx", "Existing")
    bridge, seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection([document])})()
    })
    message = bridge.append_word_text("Plan.docx", " New text")
    assert document.Content.added == [" New text"]
    assert "لم يتم حفظه" in message
    assert seen[0][0] == "app_control"


def test_excel_cell_write_validates_address_and_authorizes_before_mutation():
    sheet = FakeExcelSheet("Sheet1")
    workbook = type("Workbook", (), {
        "Name": "Budget.xlsx", "Worksheets": FakeCollection([sheet])
    })()
    bridge, seen = make_bridge({"Excel.Application": type("Excel", (), {
        "Workbooks": FakeCollection([workbook])
    })()})
    bridge.set_excel_cell("Budget.xlsx", "Sheet1", "B2", "250")
    assert sheet.cells["B2"] == "250"
    assert seen[0][0] == "app_control"
    with pytest.raises(OfficeAutomationError):
        bridge.set_excel_cell("Budget.xlsx", "Sheet1", "XFE1", "bad")


def test_denied_write_does_not_mutate_word_document():
    document = FakeWordDocument("Plan.docx", "Existing")
    bridge, _seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection([document])})()
    }, denied=True)
    with pytest.raises(PermissionError):
        bridge.append_word_text("Plan.docx", "Must not happen")
    assert document.Content.added == []


def test_ambiguous_open_document_name_is_rejected():
    docs = [
        FakeWordDocument("Plan.docx", "one"),
        FakeWordDocument("Plan.docx", "two"),
    ]
    bridge, _seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection(docs)})()
    })
    with pytest.raises(OfficeAutomationError, match="غير فريد"):
        bridge.read_open_document("word", "Plan.docx")


def test_powerpoint_add_slide_requires_permission_and_changes_memory_only():
    class FakeTextRange:
        def __init__(self):
            self.Text = ""

    class FakeTextFrame:
        def __init__(self):
            self.TextRange = FakeTextRange()

    class FakeShape:
        def __init__(self):
            self.TextFrame = FakeTextFrame()

    class FakeShapes:
        def __init__(self):
            self.Title = FakeShape()
            self._body = FakeShape()

        def Placeholders(self, index):
            assert index == 2
            return self._body

    class FakeSlide:
        def __init__(self):
            self.Shapes = FakeShapes()

    class FakeSlides(FakeCollection):
        def Add(self, index, layout):
            assert index == self.Count + 1 and layout == 2
            slide = FakeSlide()
            self._items.append(slide)
            self.Count = len(self._items)
            return slide

    presentation = type("Presentation", (), {"Name": "Deck.pptx", "Slides": FakeSlides([])})()
    bridge, seen = make_bridge({
        "PowerPoint.Application": type("PowerPoint", (), {
            "Presentations": FakeCollection([presentation])
        })()
    })
    message = bridge.add_powerpoint_slide("Deck.pptx", "Title", "Body")
    assert presentation.Slides.Count == 1
    assert presentation.Slides._items[0].Shapes.Title.TextFrame.TextRange.Text == "Title"
    assert "لم يتم حفظه" in message
    assert seen[0][0] == "app_control"


def test_explicit_save_is_a_separate_app_control_operation():
    document = FakeWordDocument("Plan.docx", "Existing")
    bridge, seen = make_bridge({
        "Word.Application": type("Word", (), {"Documents": FakeCollection([document])})()
    })
    assert bridge.save_open_document("word", "Plan.docx") == "تم حفظ المستند المفتوح إلى مساره الحالي."
    assert document.Saved is True
    assert seen[0][0] == "app_control"


def test_agent_tools_expose_office_features_only_behind_local_permissions():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "modules" / "services" / "agent_tools.py").read_text(encoding="utf-8")
    assert "if not privacy_local and _screen_local_allowed() and os.name == 'nt':" in source
    for tool in (
        "office_list_open_documents",
        "office_read_open_document",
        "office_append_word_text",
        "office_set_excel_cell",
        "office_add_powerpoint_slide",
        "office_save_open_document",
    ):
        assert f"Tool(\\n                    '{tool}'" in source or f"Tool('{tool}'" in source
    assert "permission='privacy_read'" in source
    assert "permission='app_control'" in source
    assert "_office_bridge.save_open_document" in source
