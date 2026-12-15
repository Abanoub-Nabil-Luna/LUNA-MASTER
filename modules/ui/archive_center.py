# -*- coding: utf-8 -*-
"""Optional local archive UI over the single ArchiveIndex store.

The archive contains metadata and hashes only. It never copies, moves, uploads,
or deletes a user's original file.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QSpinBox, QVBoxLayout,
)


class ArchiveCenterError(ValueError):
    """The archive UI was not given a valid ArchiveIndex."""


class ArchiveCenterController:
    """Small UI controller; ArchiveIndex remains the only persistence owner."""

    def __init__(self, archive_index: Any):
        if archive_index is None or not callable(getattr(archive_index, "index_file", None)):
            raise ArchiveCenterError("ArchiveIndex is required.")
        self.index = archive_index

    def add_file(self, path: str | Path, tags=()) -> dict:
        return dict(self.index.index_file(path, tags=tags))

    def list_items(self, query: str = "", tag: str | None = None) -> list[dict]:
        return list(self.index.list_items(query=query, tag=tag, include_expired=True))

    def stats(self) -> dict:
        return dict(self.index.stats())

    def add_tag(self, path: str, tag: str) -> bool:
        item = self.index.get_item(path)
        if not item or not str(tag or "").strip():
            return False
        tags = list(item.get("tags") or [])
        tags.append(str(tag).strip())
        return bool(self.index.update_tags(path, tags))

    def remove_record(self, path: str) -> bool:
        return bool(self.index.remove(path))

    def duplicates(self) -> list[list[dict]]:
        return list(self.index.find_duplicates())

    def set_retention(self, days: int | None) -> int:
        return int(self.index.set_retention_policy(days))

    def preview_expired(self, now=None) -> dict:
        return dict(self.index.purge_expired(now, dry_run=True))

    def purge_expired(self, *, confirmed: bool = False, now=None) -> dict:
        return dict(self.index.purge_expired(now, dry_run=not confirmed))


class ArchiveCenterDialog(QDialog):
    """Visible archive manager: search, tags, duplicate review, retention preview."""

    def __init__(self, controller: ArchiveCenterController, parent=None):
        super().__init__(parent)
        if controller is None:
            raise ArchiveCenterError("ArchiveCenterController is required.")
        self.controller = controller
        self.setWindowTitle("الأرشيف الذكي")
        self.setMinimumSize(760, 560)

        layout = QVBoxLayout(self)
        heading = QLabel("الأرشيف الذكي")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)
        layout.addWidget(QLabel(
            "يحفظ الأرشيف محليًا على هذا الجهاز بيانات وصفية وبصمة الملف والوسوم فقط. "
            "لا يحفظ محتوى الملفات ولا يحذفها أو ينقلها أو يرفعها."
        ))

        search_row = QHBoxLayout()
        self.search = QLineEdit(self)
        self.search.setPlaceholderText("ابحث باسم الملف أو مساره...")
        self.search.setClearButtonEnabled(True)
        self.tag_filter = QLineEdit(self)
        self.tag_filter.setPlaceholderText("تصفية بالوسم")
        self.tag_filter.setClearButtonEnabled(True)
        search_row.addWidget(self.search, 2)
        search_row.addWidget(self.tag_filter, 1)
        layout.addLayout(search_row)

        self.items = QListWidget(self)
        self.items.setAlternatingRowColors(True)
        layout.addWidget(self.items, 1)

        self.stats_label = QLabel("")
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.stats_label)
        layout.addWidget(self.status_label)

        actions = QHBoxLayout()
        self.add_button = QPushButton("＋ إضافة ملفات")
        self.open_button = QPushButton("فتح المجلد")
        self.tag_button = QPushButton("إضافة وسم")
        self.remove_button = QPushButton("إزالة السجل")
        self.duplicates_button = QPushButton("كشف التكرار")
        for button in (self.add_button, self.open_button, self.tag_button,
                       self.remove_button, self.duplicates_button):
            actions.addWidget(button)
        layout.addLayout(actions)

        retention = QHBoxLayout()
        self.retention_days = QSpinBox(self)
        self.retention_days.setRange(1, 36500)
        self.keep_forever = QCheckBox("بدون انتهاء")
        current_retention = getattr(self.controller.index, "retention_days", None)
        if current_retention is None:
            self.keep_forever.setChecked(True)
            self.retention_days.setValue(365)
        else:
            self.retention_days.setValue(max(1, min(int(current_retention), 36500)))
        self.retention_days.setEnabled(not self.keep_forever.isChecked())
        self.keep_forever.toggled.connect(
            lambda checked: self.retention_days.setEnabled(not checked)
        )
        self.retention_button = QPushButton("حفظ سياسة الاحتفاظ")
        self.purge_button = QPushButton("معاينة/تنظيف السجلات المنتهية")
        retention.addWidget(QLabel("الاحتفاظ بالأيام:"))
        retention.addWidget(self.retention_days)
        retention.addWidget(self.keep_forever)
        retention.addWidget(self.retention_button)
        retention.addWidget(self.purge_button)
        layout.addLayout(retention)

        self.search.textChanged.connect(self.refresh)
        self.tag_filter.textChanged.connect(self.refresh)
        self.add_button.clicked.connect(self.add_files)
        self.open_button.clicked.connect(self.open_location)
        self.tag_button.clicked.connect(self.add_tag)
        self.remove_button.clicked.connect(self.remove_record)
        self.duplicates_button.clicked.connect(self.show_duplicates)
        self.retention_button.clicked.connect(self.save_retention)
        self.purge_button.clicked.connect(self.preview_and_purge)
        self.items.itemDoubleClicked.connect(lambda *_: self.open_location())
        self.refresh()

    def _selected_path(self) -> str:
        item = self.items.currentItem()
        return str(item.data(Qt.UserRole) or "") if item is not None else ""

    def refresh(self, *_args) -> None:
        self.items.clear()
        try:
            rows = self.controller.list_items(
                self.search.text().strip(),
                self.tag_filter.text().strip() or None,
            )
            for record in rows:
                path = str(record.get("path") or "")
                status = " · الملف غير موجود" if path and not Path(path).is_file() else ""
                tags = ", ".join(str(tag) for tag in record.get("tags", []))
                label = (
                    f'{record.get("name", Path(path).name)} · '
                    f'{int(record.get("size", 0)):,} bytes'
                    + (f' · الوسوم: {tags}' if tags else "")
                    + status
                )
                row = QListWidgetItem(label)
                row.setData(Qt.UserRole, path)
                row.setToolTip(path)
                self.items.addItem(row)
            stats = self.controller.stats()
            self.stats_label.setText(
                f'الملفات المفهرسة: {stats.get("files", 0)} · '
                f'الحجم الإجمالي المسجل: {stats.get("total_size", 0):,} بايت · '
                f'السجلات المنتهية: {stats.get("expired_files", 0)}'
            )
        except Exception as error:
            self.status_label.setText("تعذر تحديث الأرشيف: " + type(error).__name__)

    def add_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "إضافة ملفات إلى الأرشيف")
        if not paths:
            return
        answer = QMessageBox.question(
            self,
            "إضافة ملفات إلى الأرشيف",
            f"سيُحفظ لكل ملف الاسم والمسار والحجم وبصمة SHA-256 والوسوم فقط. "
            f"لن يُنسخ المحتوى أو يُنقل أو يُرفع إلى الإنترنت. متابعة فهرسة {len(paths)} ملفًا؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        added, errors = 0, []
        for path in paths:
            try:
                result = self.controller.add_file(path)
                if result.get("status") == "ok":
                    added += 1
                else:
                    errors.append(f'{Path(path).name}: {result.get("status")}')
            except Exception as error:
                errors.append(f'{Path(path).name}: {type(error).__name__}')
        self.status_label.setText(
            f'تمت فهرسة {added} ملفًا. '
            + (" · " + "؛ ".join(errors[:5]) if errors else "")
            + " · لم تُمس الملفات الأصلية."
        )
        self.refresh()

    def open_location(self) -> None:
        path = self._selected_path()
        if not path:
            self.status_label.setText("حدد عنصرًا أولًا.")
            return
        target = Path(path)
        if not target.exists():
            self.status_label.setText("الملف الأصلي غير موجود في مساره المسجل.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target.parent)))

    def add_tag(self) -> None:
        path = self._selected_path()
        if not path:
            self.status_label.setText("حدد عنصرًا أولًا.")
            return
        tag, accepted = QInputDialog.getText(self, "إضافة وسم", "اسم الوسم:")
        if accepted and tag.strip():
            self.status_label.setText(
                "تم تحديث الوسوم." if self.controller.add_tag(path, tag)
                else "تعذر تحديث الوسوم."
            )
            self.refresh()

    def remove_record(self) -> None:
        path = self._selected_path()
        if not path:
            self.status_label.setText("حدد عنصرًا أولًا.")
            return
        answer = QMessageBox.question(
            self, "إزالة سجل الأرشيف",
            "سيُزال السجل المحلي فقط. لن يُحذف الملف الأصلي. هل تريد المتابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.status_label.setText(
                "تمت إزالة سجل الأرشيف فقط." if self.controller.remove_record(path)
                else "تعذر إزالة السجل."
            )
            self.refresh()

    def show_duplicates(self) -> None:
        groups = self.controller.duplicates()
        if not groups:
            self.status_label.setText("لم يتم العثور على ملفات متطابقة بالبصمة.")
            return
        lines = []
        for group in groups[:20]:
            lines.append(" • ".join(str(item.get("name", "")) for item in group))
        QMessageBox.information(self, "الملفات المتطابقة", "\n\n".join(lines))

    def save_retention(self) -> None:
        days = None if self.keep_forever.isChecked() else self.retention_days.value()
        try:
            updated = self.controller.set_retention(days)
            self.status_label.setText(
                "تم حفظ سياسة الاحتفاظ بلا تاريخ انتهاء." if days is None
                else f"تم حفظ سياسة {days} يومًا وتحديث {updated} سجلًا."
            )
            self.refresh()
        except Exception as error:
            self.status_label.setText("تعذر حفظ سياسة الاحتفاظ: " + type(error).__name__)

    def preview_and_purge(self) -> None:
        preview = self.controller.preview_expired()
        count = int(preview.get("count", 0))
        if count <= 0:
            self.status_label.setText("لا توجد سجلات منتهية.")
            return
        answer = QMessageBox.question(
            self, "تنظيف سجلات الأرشيف",
            f"انتهت مدة {count} سجلًا. سيُحذف السجل المحلي فقط ولن تُحذف الملفات الأصلية. متابعة؟",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            result = self.controller.purge_expired(confirmed=True)
            self.status_label.setText(
                f"تم تنظيف {result.get('count', 0)} سجلًا منتهيًا. الملفات الأصلية لم تُحذف."
            )
            self.refresh()


def show_archive_center(archive_index: Any, parent=None) -> int:
    dialog = ArchiveCenterDialog(ArchiveCenterController(archive_index), parent=parent)
    return dialog.exec()


__all__ = [
    "ArchiveCenterController", "ArchiveCenterDialog", "ArchiveCenterError",
    "show_archive_center",
]
