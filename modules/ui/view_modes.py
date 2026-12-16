"""Reusable collection view modes, selection, sorting and pagination controls."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from threading import RLock
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Sequence

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import StatusBadge


class ViewMode(str, Enum):
    GRID = "grid"
    LIST = "list"
    COMPACT = "compact"


class SortDirection(str, Enum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


@dataclass(frozen=True, slots=True)
class SortOption:
    key: str
    title: str
    default_direction: SortDirection = SortDirection.ASCENDING

    def __post_init__(self) -> None:
        if not str(self.key or "").strip() or not str(self.title or "").strip():
            raise ValueError("sort option key and title are required")
        object.__setattr__(self, "default_direction", SortDirection(self.default_direction))


@dataclass(frozen=True, slots=True)
class ViewPreferences:
    mode: ViewMode = ViewMode.GRID
    sort_by: str = "name"
    direction: SortDirection = SortDirection.ASCENDING
    density: int = 2
    page_size: int = 30
    group_by: str = ""
    filters: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "mode", ViewMode(self.mode))
        object.__setattr__(self, "direction", SortDirection(self.direction))
        object.__setattr__(self, "density", max(1, min(5, int(self.density))))
        object.__setattr__(self, "page_size", max(5, min(500, int(self.page_size))))
        object.__setattr__(self, "filters", MappingProxyType(dict(self.filters or {})))


class ViewPreferencesStore:
    """Thread-safe per-view preference store."""

    def __init__(self) -> None:
        self._values: dict[str, ViewPreferences] = {}
        self._lock = RLock()

    def get(self, view_id: str) -> ViewPreferences:
        with self._lock:
            return self._values.get(str(view_id), ViewPreferences())

    def set(self, view_id: str, preferences: ViewPreferences) -> None:
        if not isinstance(preferences, ViewPreferences):
            raise TypeError("preferences must be ViewPreferences")
        with self._lock:
            self._values[str(view_id)] = preferences

    def update(self, view_id: str, **changes: Any) -> ViewPreferences:
        current = self.get(view_id)
        updated = replace(current, **changes)
        self.set(view_id, updated)
        return updated

    def remove(self, view_id: str) -> bool:
        with self._lock:
            return self._values.pop(str(view_id), None) is not None

    def snapshot(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            values = dict(self._values)
        return {
            key: {
                "mode": value.mode.value,
                "sort_by": value.sort_by,
                "direction": value.direction.value,
                "density": value.density,
                "page_size": value.page_size,
                "group_by": value.group_by,
                "filters": dict(value.filters),
            }
            for key, value in values.items()
        }


class SelectionModel(QObject):
    """Stable-key selection model with range selection and stale-key pruning."""

    changed = Signal(object)
    selection_count_changed = Signal(int)

    def __init__(self, parent=None, *, multi_select: bool = True) -> None:
        super().__init__(parent)
        self.multi_select = bool(multi_select)
        self._selected: list[str] = []
        self._anchor = ""

    def selected(self) -> tuple[str, ...]:
        return tuple(self._selected)

    def count(self) -> int:
        return len(self._selected)

    def contains(self, key: str) -> bool:
        return str(key) in self._selected

    def select(self, key: str, *, additive: bool = False) -> None:
        identity = str(key)
        if not identity:
            raise ValueError("selection key is required")
        if not self.multi_select or not additive:
            self._selected = [identity]
        elif identity not in self._selected:
            self._selected.append(identity)
        self._anchor = identity
        self._emit()

    def toggle(self, key: str) -> None:
        identity = str(key)
        if identity in self._selected:
            self._selected.remove(identity)
        elif self.multi_select:
            self._selected.append(identity)
        else:
            self._selected = [identity]
        self._anchor = identity
        self._emit()

    def select_range(self, keys: Sequence[str], target: str) -> None:
        ordered = [str(item) for item in keys]
        if target not in ordered:
            raise KeyError(target)
        anchor = self._anchor if self._anchor in ordered else target
        start, end = sorted((ordered.index(anchor), ordered.index(target)))
        selected = ordered[start:end + 1]
        self._selected = selected if self.multi_select else [target]
        self._anchor = anchor
        self._emit()

    def select_all(self, keys: Iterable[str]) -> None:
        values = list(dict.fromkeys(str(item) for item in keys if str(item)))
        self._selected = values if self.multi_select else values[:1]
        self._anchor = self._selected[0] if self._selected else ""
        self._emit()

    def invert(self, keys: Iterable[str]) -> None:
        current = set(self._selected)
        candidates = [str(item) for item in keys if str(item) not in current]
        self._selected = candidates if self.multi_select else candidates[:1]
        self._anchor = self._selected[0] if self._selected else ""
        self._emit()

    def prune(self, available: Iterable[str]) -> int:
        allowed = {str(item) for item in available}
        before = len(self._selected)
        self._selected = [item for item in self._selected if item in allowed]
        if self._anchor not in allowed:
            self._anchor = self._selected[-1] if self._selected else ""
        if before != len(self._selected):
            self._emit()
        return before - len(self._selected)

    def clear(self) -> None:
        if not self._selected:
            return
        self._selected.clear()
        self._anchor = ""
        self._emit()

    def _emit(self) -> None:
        snapshot = self.selected()
        self.changed.emit(snapshot)
        self.selection_count_changed.emit(len(snapshot))


class PaginationModel(QObject):
    """Page index and size model with clamped totals and stable offsets."""

    changed = Signal(int, int, int)

    def __init__(
        self, parent=None, *, page_size: int = 30,
        page_sizes: Iterable[int] = (10, 20, 30, 50, 100),
    ) -> None:
        super().__init__(parent)
        sizes = tuple(sorted({max(1, int(x)) for x in page_sizes}))
        if not sizes:
            sizes = (30,)
        self.page_sizes = sizes
        self.page_size = max(1, int(page_size))
        self.total = 0
        self.page = 0
        self._clamp_page()

    @property
    def page_count(self) -> int:
        return max(1, (self.total + self.page_size - 1) // self.page_size)

    @property
    def offset(self) -> int:
        return self.page * self.page_size

    @property
    def has_previous(self) -> bool:
        return self.page > 0

    @property
    def has_next(self) -> bool:
        return self.page + 1 < self.page_count

    @property
    def start_index(self) -> int:
        return 0 if self.total == 0 else self.offset + 1

    @property
    def end_index(self) -> int:
        return min(self.total, self.offset + self.page_size)

    def range_label(self) -> str:
        return f"{self.start_index}–{self.end_index} من {self.total}"

    def set_total(self, total: int) -> None:
        self.total = max(0, int(total))
        self._clamp_page()
        self._emit()

    def set_page(self, page: int) -> None:
        self.page = int(page)
        self._clamp_page()
        self._emit()

    def set_page_size(self, size: int) -> None:
        value = max(1, int(size))
        if value == self.page_size:
            return
        first_item = self.offset
        self.page_size = value
        self.page = first_item // value
        self._clamp_page()
        self._emit()

    def next(self) -> bool:
        if not self.has_next:
            return False
        self.page += 1
        self._emit()
        return True

    def previous(self) -> bool:
        if not self.has_previous:
            return False
        self.page -= 1
        self._emit()
        return True

    def pages_window(self, radius: int = 2) -> tuple[int, ...]:
        start = max(0, self.page - max(0, int(radius)))
        end = min(self.page_count, self.page + max(0, int(radius)) + 1)
        return tuple(range(start, end))

    def snapshot(self) -> dict[str, Any]:
        return {
            "page": self.page,
            "page_size": self.page_size,
            "page_count": self.page_count,
            "total": self.total,
            "offset": self.offset,
            "range": self.range_label(),
            "has_previous": self.has_previous,
            "has_next": self.has_next,
        }

    def _clamp_page(self) -> None:
        self.page = max(0, min(self.page, self.page_count - 1))

    def _emit(self) -> None:
        self.changed.emit(self.page, self.page_size, self.total)


class ViewModeSwitcher(QWidget):
    """Three-mode view selector with a stable selected mode."""

    mode_changed = Signal(str)

    def __init__(
        self, parent=None, *, mode: ViewMode | str = ViewMode.GRID,
        modes: Iterable[ViewMode | str] = (ViewMode.GRID, ViewMode.LIST, ViewMode.COMPACT),
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioViewModeSwitcher")
        requested_modes = tuple(dict.fromkeys(ViewMode(value) for value in modes))
        if not requested_modes:
            raise ValueError("view mode switcher needs at least one mode")
        self._mode = ViewMode(mode) if ViewMode(mode) in requested_modes else requested_modes[0]
        self.buttons: dict[ViewMode, QToolButton] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        labels = {
            ViewMode.GRID: "شبكة",
            ViewMode.LIST: "قائمة",
            ViewMode.COMPACT: "مضغوط",
        }
        for selected in requested_modes:
            button = QToolButton(self)
            button.setText(labels[selected])
            button.setCheckable(True)
            button.clicked.connect(lambda _checked=False, choice=selected: self.set_mode(choice))
            self.buttons[selected] = button
            layout.addWidget(button)
        self._sync()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="طريقة عرض العناصر", description="التبديل بين الشبكة والقائمة والعرض المضغوط", role="group"),
        )

    @property
    def mode(self) -> ViewMode:
        return self._mode

    def set_mode(self, mode: ViewMode | str) -> None:
        value = ViewMode(mode)
        if value not in self.buttons:
            raise ValueError("view mode is not available in this switcher")
        if value == self._mode:
            self._sync()
            return
        self._mode = value
        self._sync()
        self.mode_changed.emit(value.value)

    def _sync(self) -> None:
        for mode, button in self.buttons.items():
            button.blockSignals(True)
            button.setChecked(mode is self._mode)
            button.blockSignals(False)


class SortBar(QWidget):
    """Sort field and direction controls."""

    sort_changed = Signal(str, str)

    def __init__(
        self, options: Iterable[SortOption], parent=None, *,
        selected: str = "", direction: SortDirection | str | None = None,
    ) -> None:
        super().__init__(parent)
        option_items = tuple(options)
        self.options = {item.key: item for item in option_items}
        if not self.options:
            raise ValueError("sort bar requires at least one option")
        if len(self.options) != len(option_items):
            raise ValueError("duplicate sort option keys")
        self.selected = selected if selected in self.options else next(iter(self.options))
        self.direction = (
            SortDirection(direction) if direction is not None
            else self.options[self.selected].default_direction
        )
        self.combo = QComboBox(self)
        for option in self.options.values():
            self.combo.addItem(option.title, option.key)
        self.combo.setCurrentIndex(self.combo.findData(self.selected))
        self.direction_button = QToolButton(self)
        self.direction_button.setCheckable(True)
        self.direction_button.setChecked(self.direction is SortDirection.DESCENDING)
        self.direction_button.setText("↓" if self.direction is SortDirection.DESCENDING else "↑")
        self.combo.currentIndexChanged.connect(self._on_sort_changed)
        self.direction_button.toggled.connect(self._on_direction_changed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.combo)
        layout.addWidget(self.direction_button)
        apply_accessibility_contract(
            self.combo,
            AccessibilityContract(name="ترتيب العناصر", description="اختيار الحقل الذي يتم الترتيب حسبه", role="input"),
        )

    def set_sort(self, key: str, direction: SortDirection | str | None = None) -> None:
        if key not in self.options:
            raise KeyError(key)
        self.selected = key
        if direction is not None:
            self.direction = SortDirection(direction)
        self.combo.blockSignals(True)
        self.combo.setCurrentIndex(self.combo.findData(key))
        self.combo.blockSignals(False)
        self._sync_direction()
        self.sort_changed.emit(self.selected, self.direction.value)

    def _on_sort_changed(self, _index: int) -> None:
        self.selected = str(self.combo.currentData())
        self.sort_changed.emit(self.selected, self.direction.value)

    def _on_direction_changed(self, descending: bool) -> None:
        self.direction = SortDirection.DESCENDING if descending else SortDirection.ASCENDING
        self._sync_direction()
        self.sort_changed.emit(self.selected, self.direction.value)

    def _sync_direction(self) -> None:
        self.direction_button.blockSignals(True)
        self.direction_button.setChecked(self.direction is SortDirection.DESCENDING)
        self.direction_button.setText("↓" if self.direction is SortDirection.DESCENDING else "↑")
        self.direction_button.blockSignals(False)


class PaginationBar(QWidget):
    """Compact page navigation and page-size selector."""

    page_changed = Signal(int, int)

    def __init__(self, model: PaginationModel, parent=None) -> None:
        super().__init__(parent)
        self.model = model
        self.previous_button = QToolButton(self)
        self.previous_button.setText("السابق")
        self.next_button = QToolButton(self)
        self.next_button.setText("التالي")
        self.page_label = QLabel("", self)
        self.size_combo = QComboBox(self)
        for size in model.page_sizes:
            self.size_combo.addItem(str(size), size)
        index = self.size_combo.findData(model.page_size)
        if index < 0:
            self.size_combo.addItem(str(model.page_size), model.page_size)
            index = self.size_combo.findData(model.page_size)
        self.size_combo.setCurrentIndex(index)
        self.previous_button.clicked.connect(model.previous)
        self.next_button.clicked.connect(model.next)
        self.size_combo.currentIndexChanged.connect(
            lambda _index: model.set_page_size(int(self.size_combo.currentData()))
        )
        self.model.changed.connect(self._sync)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.previous_button)
        layout.addWidget(self.page_label, 1)
        layout.addWidget(self.size_combo)
        layout.addWidget(self.next_button)
        self._sync(model.page, model.page_size, model.total)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="التنقل بين الصفحات", description="تحديد صفحة النتائج وحجم الصفحة", role="navigation"),
        )

    def _sync(self, page: int, page_size: int, total: int) -> None:
        self.previous_button.setEnabled(self.model.has_previous)
        self.next_button.setEnabled(self.model.has_next)
        self.page_label.setText(
            f"صفحة {page + 1} من {self.model.page_count} — {self.model.range_label()}"
        )
        index = self.size_combo.findData(page_size)
        if index < 0:
            self.size_combo.blockSignals(True)
            self.size_combo.addItem(str(page_size), page_size)
            index = self.size_combo.findData(page_size)
            self.size_combo.setCurrentIndex(index)
            self.size_combo.blockSignals(False)
        else:
            self.size_combo.blockSignals(True)
            self.size_combo.setCurrentIndex(index)
            self.size_combo.blockSignals(False)
        self.page_changed.emit(page, page_size)


class SelectionToolbar(QWidget):
    """Bulk-action toolbar that appears only when selection is non-empty."""

    action_requested = Signal(str, object)

    def __init__(
        self, selection: SelectionModel,
        actions: Iterable[tuple[str, str]], parent=None,
    ) -> None:
        super().__init__(parent)
        self.selection = selection
        self.setObjectName("veioSelectionToolbar")
        self.count_badge = StatusBadge("0 محدد", self)
        self.clear_button = QToolButton(self)
        self.clear_button.setText("إلغاء التحديد")
        self.clear_button.clicked.connect(selection.clear)
        self.action_buttons: dict[str, QToolButton] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.count_badge)
        for key, title in actions:
            button = QToolButton(self)
            button.setText(title)
            button.clicked.connect(
                lambda _checked=False, action=key: self.action_requested.emit(
                    action, self.selection.selected(),
                )
            )
            self.action_buttons[str(key)] = button
            layout.addWidget(button)
        layout.addWidget(self.clear_button)
        self.selection.selection_count_changed.connect(self._sync)
        self._sync(selection.count())
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="إجراءات العناصر المحددة", description="تطبيق إجراء على مجموعة العناصر المختارة", role="toolbar"),
        )

    def _sync(self, count: int) -> None:
        self.setVisible(count > 0)
        self.count_badge.setText(f"{count} محدد")


class ViewPreferencesController(QObject):
    """Updates a per-view preference store and emits typed changes."""

    changed = Signal(object)

    def __init__(
        self, view_id: str, store: ViewPreferencesStore, parent=None,
    ) -> None:
        super().__init__(parent)
        self.view_id = str(view_id)
        self.store = store
        self.preferences = store.get(self.view_id)

    def update(self, **changes: Any) -> ViewPreferences:
        self.preferences = replace(self.preferences, **changes)
        self.store.set(self.view_id, self.preferences)
        self.changed.emit(self.preferences)
        return self.preferences

    def set_mode(self, mode: ViewMode | str) -> ViewPreferences:
        return self.update(mode=ViewMode(mode))

    def set_sort(self, key: str, direction: SortDirection | str) -> ViewPreferences:
        return self.update(sort_by=str(key), direction=SortDirection(direction))

    def set_filters(self, filters: Mapping[str, Any]) -> ViewPreferences:
        return self.update(filters=dict(filters))


__all__ = [
    "PaginationBar", "PaginationModel", "SelectionModel", "SelectionToolbar",
    "SortBar", "SortDirection", "SortOption", "ViewMode",
    "ViewModeSwitcher", "ViewPreferences", "ViewPreferencesController",
    "ViewPreferencesStore",
]
