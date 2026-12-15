"""Interactive local archive browser for VEIO's Group 13 center.

The page indexes only user-selected local files. It never uploads, moves, or
deletes source files. Expiry cleanup removes archive metadata rows only and
requires an explicit confirmation from the user.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def _tags_from_text(value: str) -> list[str]:
    return [part.strip() for part in str(value or "").split(",") if part.strip()]


def build_smart_archive_panel(parent: QWidget, service: Any, document_reader=None) -> QWidget:
    """Build the searchable archive UI over GroupThirteenServices."""
    panel = QWidget(parent)
    panel.setObjectName("veioSmartArchivePanel")
    panel.setLayoutDirection(Qt.RightToLeft)

    outer = QVBoxLayout(panel)
    outer.setContentsMargins(0, 0, 0, 0)

    scroll = QScrollArea(panel)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    outer.addWidget(scroll)

    content = QWidget()
    content.setLayoutDirection(Qt.RightToLeft)
    layout = QVBoxLayout(content)
    layout.setContentsMargins(10, 8, 10, 10)
    layout.setSpacing(9)
    scroll.setWidget(content)

    intro = QLabel(
        "الأرشيف يحفظ بيانات الفهرسة والوسوم والبصمة محليًا. "
        "فهرسة النص اختيارية وبموافقة منفصلة؛ على Windows يُشفّر النص المستخرج "
        "بحماية DPAPI المرتبطة بحساب Windows الحالي قبل حفظه في SQLite. "
        "لا يمكن نقل النص المحمي تلقائيًا إلى حساب Windows آخر. الملفات الأصلية لا تُرفع ولا تُحذف."
    )
    intro.setObjectName("archiveIntro")
    intro.setWordWrap(True)
    layout.addWidget(intro)

    legacy_backup_retained = bool(
        callable(getattr(service, "archive_legacy_backup_retained", None))
        and service.archive_legacy_backup_retained()
    )
    if legacy_backup_retained:
        legacy_notice = QLabel(
            "تنبيه: نسخة قاعدة الأرشيف القديمة ما زالت محفوظة كما هي للرجوع. "
            "قد تحتوي نصوصًا تاريخية غير مشفّرة؛ لا تحذفها إلا بعد التأكد من سلامة "
            "الأرشيف الجديد ووجود نسخة احتياطية مناسبة."
        )
        legacy_notice.setObjectName("archiveLegacyBackupNotice")
        legacy_notice.setWordWrap(True)
        layout.addWidget(legacy_notice)

    unprotected_legacy_content = bool(
        callable(getattr(service, "archive_has_unprotected_legacy_content", None))
        and service.archive_has_unprotected_legacy_content()
    )
    if unprotected_legacy_content:
        unprotected_notice = QLabel(
            "تحذير خصوصية: قاعدة الأرشيف الحالية تحتوي محتوى مفهرسًا قديمًا غير مشفّر "
            "أو أن ضغط الترحيل لم يكتمل. لم يتم عرض هذا النص أو فهرسة نص جديد. "
            "افتح الأرشيف على Windows بحساب المستخدم الأصلي ودع حماية DPAPI تكتمل؛ "
            "لا تنسخ قاعدة البيانات أو تشاركها قبل ذلك."
        )
        unprotected_notice.setObjectName("archiveUnprotectedLegacyContentNotice")
        unprotected_notice.setWordWrap(True)
        layout.addWidget(unprotected_notice)

    migration_error = str(getattr(service, "archive_migration_error", "") or "")
    if migration_error:
        migration_notice = QLabel(
            "تعذر إكمال ترحيل قاعدة الأرشيف القديمة تلقائيًا. النسخة القديمة ما زالت محفوظة. "
            f"حالة الترحيل: {migration_error[:120]}. لا تحذف النسخة القديمة."
        )
        migration_notice.setObjectName("archiveMigrationErrorNotice")
        migration_notice.setWordWrap(True)
        layout.addWidget(migration_notice)

    stats_label = QLabel("جاري قراءة إحصاءات الأرشيف…")
    stats_label.setObjectName("archiveStatsLabel")
    layout.addWidget(stats_label)

    pending_path: dict[str, str] = {"value": ""}
    selected_path: dict[str, str] = {"value": ""}
    records_by_path: dict[str, dict[str, Any]] = {}

    pick_row = QHBoxLayout()
    picked_file_label = QLabel("لم يتم اختيار ملف بعد")
    picked_file_label.setObjectName("archivePickedFile")
    picked_file_label.setWordWrap(True)
    pick_button = QPushButton("اختيار ملف من الجهاز")
    pick_button.setObjectName("archivePickButton")
    index_button = QPushButton("إضافة إلى الأرشيف")
    index_button.setObjectName("archiveIndexButton")
    index_button.setEnabled(False)
    pick_row.addWidget(picked_file_label, 1)
    pick_row.addWidget(pick_button)
    pick_row.addWidget(index_button)
    layout.addLayout(pick_row)

    new_tags = QLineEdit()
    new_tags.setObjectName("archiveNewTags")
    new_tags.setPlaceholderText("وسوم الملف الجديد، افصل بينها بفاصلة (مثال: دراسة، مهم)")
    layout.addWidget(new_tags)
    index_content_checkbox = QCheckBox("استخراج النص وحفظه محليًا للبحث داخل محتوى المستند")
    index_content_checkbox.setObjectName("archiveIndexContentCheckbox")
    index_content_checkbox.setChecked(False)
    content_protection_available = bool(
        callable(getattr(service, "archive_content_indexing_available", None))
        and service.archive_content_indexing_available()
    )
    index_content_checkbox.setEnabled(callable(document_reader) and content_protection_available)
    protection_error = (
        str(service.archive_content_indexing_error())
        if callable(getattr(service, "archive_content_indexing_error", None))
        else ""
    )
    index_content_checkbox.setToolTip(
        "سيتم تشفير النص المستخرج عبر حماية Windows DPAPI المرتبطة بحساب Windows الحالي "
        "قبل حفظه في قاعدة SQLite المحلية. لا يمكن فتح النص من حساب Windows آخر."
        if content_protection_available
        else "فهرسة المحتوى معطلة: لا تتوفر حماية محلية مدعومة لتشفير النص قبل حفظه."
        + (f" سبب التوقف: {protection_error}" if protection_error else "")
    )
    layout.addWidget(index_content_checkbox)

    search_row = QHBoxLayout()
    search_input = QLineEdit()
    search_input.setObjectName("archiveSearchInput")
    search_input.setPlaceholderText("ابحث باسم الملف أو مساره أو النص المستخرج…")
    tag_filter = QLineEdit()
    tag_filter.setObjectName("archiveTagFilter")
    tag_filter.setPlaceholderText("تصفية حسب الوسم")
    search_button = QPushButton("بحث")
    search_button.setObjectName("archiveSearchButton")
    refresh_button = QPushButton("تحديث")
    refresh_button.setObjectName("archiveRefreshButton")
    search_row.addWidget(search_input, 2)
    search_row.addWidget(tag_filter, 1)
    search_row.addWidget(search_button)
    search_row.addWidget(refresh_button)
    layout.addLayout(search_row)

    archive_list = QListWidget()
    archive_list.setObjectName("veioArchiveItems")
    archive_list.setMinimumHeight(150)
    layout.addWidget(archive_list)

    selected_tags = QLineEdit()
    selected_tags.setObjectName("archiveSelectedTags")
    selected_tags.setPlaceholderText("وسوم العنصر المحدد")
    action_row = QHBoxLayout()
    update_tags_button = QPushButton("حفظ الوسوم")
    update_tags_button.setObjectName("archiveUpdateTagsButton")
    view_content_button = QPushButton("عرض النص المستخرج")
    view_content_button.setObjectName("archiveViewContentButton")
    remove_button = QPushButton("إزالة سجل الفهرس")
    remove_button.setObjectName("archiveRemoveButton")
    update_tags_button.setEnabled(False)
    view_content_button.setEnabled(False)
    remove_button.setEnabled(False)
    action_row.addWidget(selected_tags, 1)
    action_row.addWidget(update_tags_button)
    action_row.addWidget(view_content_button)
    action_row.addWidget(remove_button)
    layout.addLayout(action_row)

    details = QTextBrowser()
    details.setObjectName("veioArchiveDetails")
    details.setMinimumHeight(115)
    details.setOpenExternalLinks(False)
    layout.addWidget(details)

    retention_title = QLabel("سياسة الاحتفاظ بسجلات الأرشيف")
    retention_title.setObjectName("archiveRetentionTitle")
    layout.addWidget(retention_title)
    retention_row = QHBoxLayout()
    retention_days = QLineEdit()
    retention_days.setObjectName("archiveRetentionDays")
    retention_days.setPlaceholderText("عدد الأيام — اتركه فارغًا للاحتفاظ بلا انتهاء")
    retention_days.setMaximumWidth(320)
    save_retention_button = QPushButton("حفظ السياسة")
    save_retention_button.setObjectName("archiveSaveRetentionButton")
    preview_expired_button = QPushButton("معاينة السجلات المنتهية")
    preview_expired_button.setObjectName("archivePreviewExpiredButton")
    purge_expired_button = QPushButton("تنظيف السجلات المنتهية")
    purge_expired_button.setObjectName("archivePurgeExpiredButton")
    retention_row.addWidget(retention_days)
    retention_row.addWidget(save_retention_button)
    retention_row.addWidget(preview_expired_button)
    retention_row.addWidget(purge_expired_button)
    layout.addLayout(retention_row)

    retention_note = QLabel()
    retention_note.setObjectName("archiveRetentionNote")
    retention_note.setWordWrap(True)
    layout.addWidget(retention_note)

    def show_message(title: str, message: str, *, error: bool = False) -> None:
        if error:
            QMessageBox.warning(panel, title, message)
        else:
            QMessageBox.information(panel, title, message)

    def update_stats() -> None:
        try:
            stats = service.archive_stats()
            stats_label.setText(
                f"العناصر: {stats.get('files', 0)} · "
                f"الحجم الإجمالي: {stats.get('total_size', 0):,} بايت · "
                f"سجلات منتهية: {stats.get('expired_files', 0)}"
            )
        except Exception as exc:
            stats_label.setText(f"تعذر قراءة الإحصاءات: {type(exc).__name__}")

    def show_record(record: dict[str, Any]) -> None:
        selected_path["value"] = str(record.get("path", ""))
        selected_tags.setText(", ".join(str(tag) for tag in record.get("tags", [])))
        details.setPlainText(json.dumps(record, ensure_ascii=False, indent=2))
        update_tags_button.setEnabled(bool(selected_path["value"]))
        remove_button.setEnabled(bool(selected_path["value"]))
        view_content_button.setEnabled(
            bool(selected_path["value"]) and bool(record.get("content_indexed"))
        )

    def refresh_items(select_path: str | None = None) -> None:
        archive_list.clear()
        records_by_path.clear()
        try:
            rows = service.list_archived(
                query=search_input.text().strip(),
                tag=tag_filter.text().strip() or None,
            )
        except Exception as exc:
            details.setPlainText(f"تعذر قراءة الأرشيف: {type(exc).__name__}: {exc}")
            update_stats()
            return

        for record in rows:
            path = str(record.get("path", ""))
            records_by_path[path] = record
            tags = "، ".join(str(tag) for tag in record.get("tags", [])) or "بلا وسوم"
            content_status = (
                f" · نص مفهرس: {int(record.get('content_chars', 0)):,} حرف"
                if record.get("content_indexed") else ""
            )
            label = (
                f"{record.get('name', Path(path).name)}\n"
                f"{tags} · {int(record.get('size', 0)):,} بايت"
                + content_status
            )
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, path)
            archive_list.addItem(item)
            if select_path and path == select_path:
                archive_list.setCurrentItem(item)

        if archive_list.count() == 0:
            details.setPlainText("لا توجد عناصر تطابق البحث الحالي.")
            selected_path["value"] = ""
            selected_tags.clear()
            update_tags_button.setEnabled(False)
            view_content_button.setEnabled(False)
            remove_button.setEnabled(False)
        elif not select_path:
            archive_list.setCurrentRow(0)

        update_stats()

    def pick_file() -> None:
        path, _ = QFileDialog.getOpenFileName(
            panel,
            "اختيار ملف لأرشفته",
            str(Path.home()),
            "كل الملفات (*.*)",
        )
        if not path:
            return
        pending_path["value"] = str(Path(path).expanduser())
        picked_file_label.setText(pending_path["value"])
        index_button.setEnabled(True)

    def index_selected_file() -> None:
        path = pending_path["value"]
        if not path:
            show_message("اختيار ملف", "اختر ملفًا أولًا.", error=True)
            return
        try:
            result = service.archive_file(path, tags=_tags_from_text(new_tags.text()))
            if result.get("status") != "ok":
                show_message(
                    "تعذر فهرسة الملف",
                    str(result.get("status", "خطأ غير معروف")),
                    error=True,
                )
                return
            content_message = "تمت فهرسة بيانات الملف فقط."
            if index_content_checkbox.isChecked():
                try:
                    extracted = document_reader(path)
                    if not isinstance(extracted, str) or not extracted.strip():
                        content_message = "تمت فهرسة البيانات الوصفية، لكن لم يُستخرج نص صالح."
                    elif extracted.startswith(("لم أتمكن من استخراج نص", "لم يتم العثور على نص", "تعذر قراءة")):
                        content_message = "تمت فهرسة البيانات الوصفية؛ تعذر استخراج النص: " + extracted[:180]
                    else:
                        content_result = service.index_archive_content(path, extracted)
                        if content_result.get("status") == "ok":
                            content_message = (
                                f"تم حفظ النص المستخرج محليًا ({content_result.get('content_chars', 0):,} حرف) "
                                "وأصبح البحث يشمل محتوى المستند."
                            )
                        else:
                            content_message = (
                                "تمت فهرسة البيانات الوصفية، ولم يُحفظ النص: "
                                + str(content_result.get("status", "خطأ غير معروف"))
                            )
                except Exception as content_error:
                    content_message = (
                        "تمت فهرسة البيانات الوصفية فقط؛ تعذر استخراج النص: "
                        + type(content_error).__name__
                    )
            pending_path["value"] = ""
            picked_file_label.setText("تمت إضافة الملف إلى الأرشيف.")
            index_button.setEnabled(False)
            refresh_items(str(result.get("path", "")))
            show_message("الأرشيف الذكي", content_message)
        except Exception as exc:
            show_message("تعذر فهرسة الملف", f"{type(exc).__name__}: {exc}", error=True)

    def view_indexed_content() -> None:
        path = selected_path["value"]
        if not path:
            return
        try:
            extracted = service.get_archive_content(path)
            if extracted is None:
                show_message("النص المستخرج", "لا يوجد نص محفوظ أو أن حماية هذا الحساب غير متاحة.", error=True)
                return
            details.setPlainText(
                extracted[:6000]
                + (
                    "\n\n[تم اقتطاع المعاينة؛ النص الكامل يظل محفوظًا محليًا ومشفّرًا.]"
                    if len(extracted) > 6000 else ""
                )
            )
        except Exception as exc:
            show_message("النص المستخرج", f"{type(exc).__name__}: {exc}", error=True)

    def update_selected_tags() -> None:
        path = selected_path["value"]
        if not path:
            return
        try:
            if not service.update_archive_tags(path, _tags_from_text(selected_tags.text())):
                show_message("الوسوم", "لم يتم تحديث الوسوم. حدّث القائمة وحاول مجددًا.", error=True)
                return
            refresh_items(path)
            show_message("الوسوم", "تم حفظ الوسوم.")
        except Exception as exc:
            show_message("الوسوم", f"{type(exc).__name__}: {exc}", error=True)

    def remove_selected_record() -> None:
        path = selected_path["value"]
        if not path:
            return
        answer = QMessageBox.question(
            panel,
            "إزالة سجل الأرشيف",
            "سيتم إزالة بيانات الفهرس فقط. الملف الأصلي سيظل في مكانه دون تغيير. هل تتابع؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            removed = service.remove_archive_record(path)
            refresh_items()
            if removed:
                show_message("الأرشيف", "تمت إزالة سجل الفهرس فقط؛ لم يتم حذف الملف الأصلي.")
            else:
                show_message("الأرشيف", "لم يتم العثور على سجل لهذا الملف.", error=True)
        except Exception as exc:
            show_message("الأرشيف", f"{type(exc).__name__}: {exc}", error=True)

    def load_retention_policy() -> None:
        try:
            days = service.archive_retention_days()
            retention_days.setText("" if days is None else str(days))
            retention_note.setText(
                "لا يوجد تاريخ انتهاء تلقائي لسجلات الأرشيف."
                if days is None
                else f"تنتهي سجلات الفهرس بعد {days} يومًا من تاريخ إضافتها. لا يتم حذف الملف الأصلي."
            )
        except Exception as exc:
            retention_note.setText(f"تعذر قراءة سياسة الاحتفاظ: {type(exc).__name__}")

    def save_retention_policy() -> None:
        raw = retention_days.text().strip()
        try:
            days = None if not raw else int(raw)
            if days is not None and not 1 <= days <= 36500:
                raise ValueError("أدخل مدة بين يوم واحد و36500 يومًا.")
            updated = service.set_archive_retention(days)
            load_retention_policy()
            update_stats()
            show_message("سياسة الاحتفاظ", f"تم تحديث سياسة {updated} سجلًا.")
        except Exception as exc:
            show_message("سياسة الاحتفاظ", str(exc), error=True)

    def preview_expired() -> None:
        try:
            result = service.preview_expired_archive()
            details.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))
            if result.get("count", 0) == 0:
                retention_note.setText("لا توجد سجلات منتهية حاليًا.")
            else:
                retention_note.setText(
                    f"توجد {result['count']} سجلات منتهية. المعاينة لم تزل أي سجل أو ملف."
                )
        except Exception as exc:
            show_message("معاينة الأرشيف", f"{type(exc).__name__}: {exc}", error=True)

    def purge_expired() -> None:
        try:
            preview = service.preview_expired_archive()
            count = int(preview.get("count", 0))
            if count == 0:
                details.setPlainText(json.dumps(preview, ensure_ascii=False, indent=2))
                retention_note.setText("لا توجد سجلات منتهية حاليًا.")
                return
            answer = QMessageBox.question(
                panel,
                "تنظيف سجلات الأرشيف المنتهية",
                f"سيتم إزالة {count} سجل فهرسة منتهي فقط. لن تُحذف الملفات الأصلية. هل تريد المتابعة؟",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
            result = service.purge_expired_archive(dry_run=False)
            details.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))
            retention_note.setText(
                f"تم تنظيف {result.get('count', 0)} سجل فهرسة. لم يتم حذف الملفات الأصلية."
            )
            refresh_items()
        except Exception as exc:
            show_message("تنظيف الأرشيف", f"{type(exc).__name__}: {exc}", error=True)

    pick_button.clicked.connect(pick_file)
    index_button.clicked.connect(index_selected_file)
    search_button.clicked.connect(lambda: refresh_items())
    refresh_button.clicked.connect(lambda: refresh_items())
    search_input.returnPressed.connect(lambda: refresh_items())
    tag_filter.returnPressed.connect(lambda: refresh_items())
    archive_list.currentItemChanged.connect(
        lambda current, _previous: (
            show_record(records_by_path[str(current.data(Qt.UserRole))])
            if current and str(current.data(Qt.UserRole)) in records_by_path else None
        )
    )
    update_tags_button.clicked.connect(update_selected_tags)
    view_content_button.clicked.connect(view_indexed_content)
    remove_button.clicked.connect(remove_selected_record)
    save_retention_button.clicked.connect(save_retention_policy)
    preview_expired_button.clicked.connect(preview_expired)
    purge_expired_button.clicked.connect(purge_expired)

    refresh_items()
    load_retention_policy()
    return panel


__all__ = ["build_smart_archive_panel"]
