"""Tests for collection selection, view modes and pagination controls."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from modules.ui.view_modes import (
    PaginationBar, PaginationModel, SelectionModel, SelectionToolbar,
    SortBar, SortDirection, SortOption, ViewMode, ViewModeSwitcher,
    ViewPreferences, ViewPreferencesController, ViewPreferencesStore,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def test_view_preferences_clamp_values_and_freeze_filters():
    prefs = ViewPreferences(
        mode=ViewMode.LIST, density=9, page_size=1000,
        filters={"status": "active"},
    )
    assert prefs.mode is ViewMode.LIST
    assert prefs.density == 5
    assert prefs.page_size == 500
    assert prefs.filters["status"] == "active"
    with pytest.raises(TypeError):
        prefs.filters["status"] = "paused"


def test_view_preferences_store_updates_per_view_independently():
    store = ViewPreferencesStore()
    first = store.update("projects", mode=ViewMode.LIST, density=3)
    second = store.update("files", mode=ViewMode.COMPACT)
    assert first.mode is ViewMode.LIST
    assert second.mode is ViewMode.COMPACT
    assert store.get("projects").mode is ViewMode.LIST
    assert store.remove("files") is True


def test_view_preferences_controller_emits_typed_changes():
    controller = ViewPreferencesController("projects", ViewPreferencesStore())
    events = []
    controller.changed.connect(events.append)
    controller.set_mode("list")
    controller.set_sort("created", "descending")
    assert events[-1].sort_by == "created"
    assert events[-1].direction is SortDirection.DESCENDING


def test_selection_model_supports_single_additive_toggle_and_clear():
    model = SelectionModel()
    events = []
    model.changed.connect(events.append)
    model.select("one")
    model.select("two", additive=True)
    assert model.selected() == ("one", "two")
    model.toggle("one")
    assert model.selected() == ("two",)
    model.clear()
    assert model.count() == 0
    assert len(events) == 4


def test_selection_model_supports_range_select_all_invert_and_prune():
    model = SelectionModel()
    model.select("b")
    model.select_range(("a", "b", "c", "d"), "d")
    assert model.selected() == ("b", "c", "d")
    model.select_all(("a", "b", "c"))
    assert model.selected() == ("a", "b", "c")
    model.invert(("a", "b", "c", "d"))
    assert model.selected() == ("d",)
    assert model.prune(("a", "b")) == 1
    assert model.selected() == ()


def test_single_selection_model_never_keeps_multiple_keys():
    model = SelectionModel(multi_select=False)
    model.select("one", additive=True)
    model.select("two", additive=True)
    assert model.selected() == ("two",)
    model.select_all(("a", "b"))
    assert model.selected() == ("a",)


def test_pagination_model_tracks_offsets_ranges_and_clamps_pages():
    model = PaginationModel(page_size=10)
    model.set_total(95)
    assert model.page_count == 10
    assert model.range_label() == "1–10 من 95"
    assert model.next() is True
    assert model.offset == 10
    model.set_page(99)
    assert model.page == 9
    assert model.range_label() == "91–95 من 95"
    assert model.next() is False
    assert model.previous() is True


def test_pagination_model_preserves_first_visible_item_on_page_size_change():
    model = PaginationModel(page_size=10)
    model.set_total(100)
    model.set_page(3)
    assert model.offset == 30
    model.set_page_size(20)
    assert model.offset == 20
    assert model.page == 1


def test_pagination_model_handles_empty_totals_and_page_windows():
    model = PaginationModel(page_size=5)
    model.set_total(0)
    assert model.page_count == 1
    assert model.range_label() == "0–0 من 0"
    model.set_total(100)
    model.set_page(10)
    assert model.pages_window(1) == (9, 10, 11)


def test_view_mode_switcher_updates_selected_mode(app):
    switcher = ViewModeSwitcher()
    changes = []
    switcher.mode_changed.connect(changes.append)
    switcher.set_mode(ViewMode.LIST)
    assert switcher.mode is ViewMode.LIST
    assert switcher.buttons[ViewMode.LIST].isChecked()
    assert changes == ["list"]


def test_sort_bar_uses_default_direction_and_emits_changes(app):
    bar = SortBar((
        SortOption("name", "الاسم"),
        SortOption("created", "تاريخ الإنشاء", SortDirection.DESCENDING),
    ), selected="created")
    assert bar.direction is SortDirection.DESCENDING
    changes = []
    bar.sort_changed.connect(lambda *args: changes.append(args))
    bar.set_sort("name", SortDirection.ASCENDING)
    assert changes[-1] == ("name", "ascending")
    with pytest.raises(KeyError):
        bar.set_sort("missing")


def test_pagination_bar_tracks_model_and_page_size(app):
    model = PaginationModel(page_size=10)
    model.set_total(45)
    bar = PaginationBar(model)
    assert bar.next_button.isEnabled()
    bar.next_button.click()
    assert model.page == 1
    bar.size_combo.setCurrentIndex(bar.size_combo.findData(20))
    assert model.page_size == 20


def test_selection_toolbar_shows_actions_for_selected_items(app):
    selection = SelectionModel()
    toolbar = SelectionToolbar(selection, (("delete", "حذف"), ("share", "مشاركة")))
    assert toolbar.isHidden()
    selection.select("one")
    assert not toolbar.isHidden()
    actions = []
    toolbar.action_requested.connect(lambda *args: actions.append(args))
    toolbar.action_buttons["delete"].click()
    assert actions == [("delete", ("one",))]
    toolbar.clear_button.click()
    assert toolbar.isHidden()
