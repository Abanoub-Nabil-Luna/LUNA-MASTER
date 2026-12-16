from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path

import pytest

from modules.ui.i18n import InterfaceLanguageManager, active_language, translate_text


def test_exact_dictionary_translates_known_interface_copy_and_preserves_user_content():
    assert translate_text("محادثة جديدة", "en") == "New chat"
    assert translate_text("مشروع جديد", "en") == "New project"
    assert translate_text("New project", "ar") == "مشروع جديد"
    assert translate_text("Appearance", "ar") == "المظهر"
    assert translate_text("Model", "ar") == "النموذج"
    assert translate_text("LUNA-notes.pdf — اضغط للإزالة", "en") == "LUNA-notes.pdf — click to remove"
    assert translate_text("LUNA-notes.pdf — click to remove", "ar") == "LUNA-notes.pdf — اضغط للإزالة"
    assert translate_text("تعذّر فتح المشروع: VEIO Alpha", "en") == "Could not open project: VEIO Alpha"
    assert translate_text("تعذر تحديث الأرشيف: sqlite busy", "en") == "Could not refresh archive: sqlite busy"
    assert translate_text("تعذر فحص النوافذ: Notepad — notes.txt", "en") == "Could not inspect windows: Notepad — notes.txt"
    assert translate_text("حفظ تعديلات المشروع VEIO", "en") == "Save changes to project VEIO"
    assert translate_text("VEIO — اضغط للإزالة", "en") == "VEIO — click to remove"
    assert translate_text("تعذّر فتح المشروع: VEIO Alpha", "ar") == "تعذّر فتح المشروع: VEIO Alpha"
    assert translate_text("غرفة التحكم الهولوجرافية", "en") == "Holographic control room"
    assert translate_text("المجموعة الثانية: الذكاء المتقدم — 12 ميزة", "en") == "Group 2: Advanced Intelligence — 12 features"
    assert translate_text("مركز مهارات VEIO", "en") == "VEIO Skills Center"
    assert translate_text("تشغيل كل ميزات المجموعة الثامنة", "en") == "Enable all Group 8 features"
    assert translate_text("فعّل المجموعة الخامسة من مركز المهارات أولًا.", "en") == "Enable Group 5 from the Skills Center first."
    assert translate_text("إلغاء إيقاف الطوارئ", "en") == "Disable emergency stop"
    assert translate_text("المتصفح", "en") == "Browser"
    assert translate_text("عرض", "en") == "View"
    assert translate_text("تم إرسال الأمر.", "en") == "Command sent."
    user_text = "دي رسالة كتبها المستخدم ومش موجودة في قاموس الواجهة"
    assert translate_text(user_text, "en") == user_text


def test_unknown_provider_names_and_model_ids_are_not_rewritten():
    assert translate_text("deepseek-chat", "en") == "deepseek-chat"
    assert translate_text("Gemini 3.8 Flash", "en") == "Gemini 3.8 Flash"
    assert translate_text("project-2026-12-16", "en") == "project-2026-12-16"


def test_qt_controls_menus_combos_tabs_and_dynamic_updates_are_reversible(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QApplication, QComboBox, QLabel, QMainWindow, QMenu, QPushButton, QToolButton,
        QTabWidget, QVBoxLayout, QWidget,
    )

    app = QApplication.instance() or QApplication([])
    root = QMainWindow()
    body = QWidget(root)
    layout = QVBoxLayout(body)
    root.setCentralWidget(body)

    label = QLabel("نظرة سريعة", body)
    button = QPushButton("محادثة جديدة", body)
    button.setToolTip("إدارة النماذج")
    protected_button = QToolButton(body)
    protected_button.setText("محادثة جديدة")
    protected_button.setToolTip("LUNA-notes.pdf — اضغط للإزالة")
    protected_button.setProperty("veioI18nSkipText", True)
    protected_label = QLabel("مشروع جديد", body)
    protected_label.setProperty("veioI18nSkip", True)
    combo = QComboBox(body)
    combo.addItem("كل التطبيقات", "all")
    tabs = QTabWidget(body)
    tabs.addTab(QWidget(), "التطبيقات")
    menu = QMenu("القائمة الرئيسية والخيارات", root)
    action = menu.addAction("إظهار / إخفاء سجل المحادثات")
    for widget in (label, button, protected_button, protected_label, combo, tabs):
        layout.addWidget(widget)

    manager = InterfaceLanguageManager(app, root, language="en")
    manager.refresh()
    assert active_language() == "en"

    assert label.text() == "Quick overview"
    assert button.text() == "New chat"
    assert protected_label.text() == "مشروع جديد"
    assert protected_button.text() == "محادثة جديدة"
    assert protected_button.toolTip() == "LUNA-notes.pdf — click to remove"
    assert button.toolTip() == "Manage models"
    assert combo.itemText(0) == "All apps"
    assert tabs.tabText(0) == "Apps"
    assert menu.title() == "Main menu and options"
    assert action.text() == "Show / hide chat history"
    assert root.layoutDirection() == Qt.LeftToRight
    assert button.layoutDirection() == Qt.LeftToRight

    # Combo items and tabs can be added or relabelled after their controls exist.
    combo.addItem("نشط", "active")
    tabs.addTab(QWidget(), "الذاكرة")
    manager.refresh()
    assert combo.itemText(1) == "Active"
    assert tabs.tabText(1) == "Memory"
    combo.setItemText(1, "مؤرشف")
    manager.refresh()
    assert combo.itemText(1) == "Archived"

    # Runtime-created widgets are observed by the QApplication event filter.
    late_button = QPushButton("إغلاق", body)
    layout.addWidget(late_button)
    app.processEvents()
    assert late_button.text() == "Close"

    # Text assigned by runtime code while English is active is also reversible.
    button.setText("مشروع جديد")
    manager.refresh()
    assert button.text() == "New project"

    manager.set_language("ar")
    assert active_language() == "ar"
    assert label.text() == "نظرة سريعة"
    assert button.text() == "مشروع جديد"
    assert protected_label.text() == "مشروع جديد"
    assert protected_button.text() == "محادثة جديدة"
    assert protected_button.toolTip() == "LUNA-notes.pdf — اضغط للإزالة"
    assert combo.itemText(0) == "كل التطبيقات"
    assert tabs.tabText(0) == "التطبيقات"
    assert combo.itemText(1) == "مؤرشف"
    assert tabs.tabText(1) == "الذاكرة"
    assert menu.title() == "القائمة الرئيسية والخيارات"
    assert action.text() == "إظهار / إخفاء سجل المحادثات"
    assert late_button.text() == "إغلاق"
    assert root.layoutDirection() == Qt.RightToLeft
    assert button.layoutDirection() == Qt.RightToLeft
    assert late_button.layoutDirection() == Qt.RightToLeft

    root.close()
    app.processEvents()



def test_main_language_toggle_persists_language_and_uses_the_translation_manager():
    root = Path(__file__).resolve().parents[1]
    source = (root / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.i18n import InterfaceLanguageManager" in source
    assert "def _current_interface_language():" in source
    assert "def apply_interface_language(language):" in source
    assert "PARTIAL_FEATURES.state['ui_language'] = normalized" in source
    assert "apply_layout_direction('ltr' if normalized == 'en' else 'rtl')" in source
    assert "lang_toggle.clicked.connect(_toggle_interface_language)" in source
    assert "_ui_language_manager = InterfaceLanguageManager(" in source
    assert "settings_manage_tabs.currentChanged.connect" in source



def test_dynamic_chat_titles_protect_user_names_and_translate_only_the_empty_default():
    root = Path(__file__).resolve().parents[1]
    source = (root / "main.py").read_text(encoding="utf-8")
    start = source.index("def sync_chat_title():")
    end = source.index("\n\n_reply_reveal", start)
    block = source[start:end]
    assert "is_empty_title = title_text == UI.EMPTY_TITLE" in block
    assert "chat_title_label.setProperty('veioI18nSkip', not is_empty_title)" in block
    assert "'New chat'" in block
    assert "else title_text" in block



def test_holographic_control_room_uses_the_active_language_for_periodic_status_updates():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "core" / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8")
    assert "from modules.ui.i18n import active_language, translate_text" in source
    assert "def _tr(value: str) -> str:" in source
    assert "value_label.setText(_tr(normalized[\"value\"]))" in source
    assert "detail_label.setText(_tr(normalized[\"detail\"]))" in source
    assert "_tr(\"إلغاء إيقاف الطوارئ\")" in source
    assert "_tr(\"تفعيل إيقاف الطوارئ\")" in source



def test_feature_center_and_holographic_dialogs_use_translated_static_ui_copy():
    root = Path(__file__).resolve().parents[1]
    feature_source = (root / "modules" / "ui" / "feature_centers.py").read_text(encoding="utf-8")
    holographic_source = (root / "modules" / "core" / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8")
    assert "from modules.ui.i18n import active_language, translate_text" in holographic_source
    assert "button = QPushButton(_tr(label))" in holographic_source
    assert "title_label = QLabel(_tr(title_text))" in holographic_source
    assert "feature_sections.currentChanged.connect(load_feature_group_page)" in feature_source
    assert translate_text("عرض التطبيقات والعمليات الحالية (قراءة فقط)", "en") == "View current applications and processes (read-only)"
    assert translate_text("تشغيل كل ميزات المجموعة السادسة", "en") == "Enable all Group 6 features"



def test_static_arabic_copy_in_all_skill_groups_and_control_room_has_english_translation():
    root = Path(__file__).resolve().parents[1]
    feature_path = root / "modules" / "ui" / "feature_centers.py"
    holographic_path = root / "modules" / "core" / "ui_support" / "luna_holographic_control_room.py"
    main_path = root / "main.py"
    sources = [
        (feature_path, feature_path.read_text(encoding="utf-8")),
        (holographic_path, holographic_path.read_text(encoding="utf-8")),
    ]

    main_source = main_path.read_text(encoding="utf-8")
    group_builders = (
        "def open_group_one_center(",
        "def open_group_nine_center(",
        "def open_group_ten_center(",
        "def open_extra_center(",
        "def open_group_eleven_center(",
        "def open_group_twelve_center(",
        "def open_group_thirteen_center(",
    )
    for definition in group_builders:
        start = main_source.index(definition)
        end = main_source.find("\ndef ", start + len(definition))
        if end < 0:
            end = len(main_source)
        sources.append((main_path, main_source[start:end]))

    protected_content = {
        "يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed).",
        "أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات).",
        "أبانوب",
        "ملاحظات.txt",
        "تقرير.txt",
        "صورة.jpg",
        "أرشيف/صورة.jpg",
    }
    for path, source in sources:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type != tokenize.STRING:
                continue
            try:
                value = ast.literal_eval(token.string)
            except (SyntaxError, ValueError):
                continue
            if not isinstance(value, str):
                continue
            if not any("\u0600" <= char <= "\u06ff" for char in value):
                continue
            if value in protected_content or "{" in value or "}" in value or "\n" in value:
                continue
            assert translate_text(value, "en") != value, (
                f"Missing English UI translation in {path.name}: {value!r}"
            )



def test_study_archive_focus_and_integrations_labels_are_localized():
    assert translate_text("المعلّم الذكي", "en") == "AI Tutor"
    assert translate_text("توصيات دراستي", "en") == "My study recommendations"
    assert translate_text("افتح إعدادات Focus Assist في Windows", "en") == "Open Focus Assist settings in Windows"
    assert translate_text("الملف الأصلي غير موجود في مساره المسجل.", "en") == "The original file is missing from its recorded path."
    assert translate_text("المخزن المحلي: الحذف الدقيق والتصدير متاحان.", "en") == "Local store: precise deletion and export are available."
    assert translate_text("وضع الخصوصية الخاص يمنع اختبار اتصالات GitHub وGoogle Calendar وMCP.", "en") == "Private mode blocks tests of GitHub, Google Calendar and MCP connections."
    assert translate_text("إرفاق ملفات", "en") == "Attach files"
    assert translate_text("فريق", "en") == "Team"


def test_user_filenames_and_model_names_remain_unchanged_in_both_languages():
    for value in ("ملاحظات.txt", "تقرير.txt", "صورة.jpg", "Astra-custom-model", "deepseek-chat"):
        assert translate_text(value, "en") == value
        assert translate_text(value, "ar") == value



def test_study_archive_integrations_focus_and_composer_static_strings_are_translated():
    root = Path(__file__).resolve().parents[1]
    relative_paths = (
        "modules/ui/study_center.py",
        "modules/ui/archive_center.py",
        "modules/ui/smart_archive_page.py",
        "modules/ui/integrations_center.py",
        "modules/ui/semantic_memory_page.py",
        "modules/ui/veio_windows_focus_settings.py",
        "modules/ui/glass_chat.py",
        "modules/ui/projects_workspace_page.py",
        "modules/ui/personal_systems_center.py",
    )
    protected_content = {
        "يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed).",
        "أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات).",
        "، ",
        "؛ ",
        "٠١٢٣٤٥٦٧٨٩",
        "ملاحظات.txt",
        "تقرير.txt",
        "صورة.jpg",
        "أرشيف/صورة.jpg",
    }
    for relative_path in relative_paths:
        path = root / relative_path
        source = path.read_text(encoding="utf-8")
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type != tokenize.STRING:
                continue
            try:
                value = ast.literal_eval(token.string)
            except (SyntaxError, ValueError):
                continue
            if not isinstance(value, str):
                continue
            if not any("\u0600" <= char <= "\u06ff" for char in value):
                continue
            if value in protected_content or "{" in value or "}" in value or "\n" in value:
                continue
            assert translate_text(value, "en") != value, (
                f"Missing English UI translation in {relative_path}: {value!r}"
            )



def test_apps_and_extensions_centers_translate_all_static_ui_copy():
    root = Path(__file__).resolve().parents[1]
    relative_paths = (
        "modules/ui/veio_apps_center.py",
        "modules/ui/veio_extensions_center.py",
    )
    protected_examples = {
        '"expected_output": "ملخص موثق", "files": [], ',
    }
    for relative_path in relative_paths:
        path = root / relative_path
        source = path.read_text(encoding="utf-8")
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type != tokenize.STRING:
                continue
            try:
                value = ast.literal_eval(token.string)
            except (SyntaxError, ValueError):
                continue
            if not isinstance(value, str):
                continue
            if not any("\u0600" <= char <= "\u06ff" for char in value):
                continue
            if value in protected_examples or "{" in value or "}" in value or "\n" in value:
                continue
            assert translate_text(value, "en") != value, (
                f"Missing English UI translation in {relative_path}: {value!r}"
            )



def test_main_shell_settings_copy_and_dynamic_status_segments_are_reversible():
    exact_examples = (
        ("المهارات  ◫", "Skills  ◫"),
        ("المشروعات", "Projects"),
        ("مصادر بحث الإنترنت الفعلية المستخدمة في هذه المحادثة فقط", "Actual web-search sources used in this conversation only"),
        ("إخفاء هامش المصادر", "Hide source panel"),
        ("راجع اقتراحات VEIO وقرر ما الذي تريد تطويره.", "Review VEIO suggestions and choose what you want to improve."),
        ("تعذر تغيير النموذج", "Could not change model"),
        ("تأكيد حذف الذاكرة", "Confirm memory deletion"),
        ("الشاشة التي ستراها LUNA", "Screen LUNA will see"),
        ("الصوت المستخدم — VoiceTuT المصري", "Voice in use — Egyptian VoiceTuT"),
        ("إدارة VEIO في مكان واحد: التطبيقات وتسجيل الدخول، نماذج الذكاء الاصطناعي، المهارات والإضافات، التكاملات، وغرفة التحكم ورفيقة سطح المكتب LUNA.", "Manage VEIO in one place: apps and sign-in, AI models, skills and extensions, integrations, the control room and the LUNA desktop companion."),
    )
    for arabic, english in exact_examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic

    dynamic_examples = (
        (
            "المزود: gemini | نموذج المحادثة الحالي: gemini-3.8-flash — اضغط لتغيير الموديل",
            "Provider: gemini | Current chat model: gemini-3.8-flash — click to change model",
        ),
        ("الثيم violet_glass · زجاج مفعّل", "Theme violet_glass · Glass enabled"),
        ("3 محادثة محفوظة", "3 saved conversations"),
        ("تم تصدير 4 ذكرى إلى الملف الذي اخترته.", "Exported 4 memories to the file you selected."),
        ("لهذه الرسالة: ويب، فريق", "For this message: ويب، فريق"),
        ("📎 المرفقات: CV.pdf، invoice.pdf", "📎 Attachments: CV.pdf، invoice.pdf"),
        ("معلّقة: 1 | مقبولة: 2 | مرفوضة: 0", "Pending: 1 | Accepted: 2 | Rejected: 0"),
        ("مصادر محلية مباشرة · استدعاءات الموديل: 2", "Live local sources · Model calls: 2"),
        ("تعذر تغيير النموذج: deepseek", "Could not change model: deepseek"),
        ("تعذرت الأرشفة: permission denied", "Could not archive: permission denied"),
    )
    for arabic, english in dynamic_examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic

    for literal in ("gemini-3.8-flash", "deepseek", "CV.pdf", "invoice.pdf", "violet_glass"):
        assert translate_text(literal, "en") == literal
        assert translate_text(literal, "ar") == literal



def test_study_menu_artifact_settings_and_command_palette_secondary_copy():
    examples = (
        ("مقارنة مفاهيم", "Compare concepts"),
        ("اكتب المفهوم الأول:", "Enter the first concept:"),
        ("افتح مركز الدراسة", "Open Study Center"),
        ("اختبار تكيفي 10 أسئلة", "10-question adaptive test"),
        ("اسم الجهاز المربوط الذي ستمنحه صلاحية study:sync:", "Name of the connected device to grant study:sync permission:"),
        ("معاينة معزولة للإصدار المحدد", "Preview selected version in isolation"),
        ("قارن الإصدارين", "Compare versions"),
        ("المفتاح صالح", "Key is valid"),
        ("الرصيد غير كافٍ", "Insufficient balance"),
        ("تم حفظ صوت LUNA للاستخدام في الردود القادمة.", "LUNA's voice was saved for future replies."),
        ("لا توجد نتائج مطابقة — جرّب كلمة أخرى.", "No matching results — try another term."),
        ("موافقات معلقة: لا شيء", "Pending approvals: none"),
        ("مركز الدراسة", "Study center"),
        ("المهام", "Tasks"),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic


def test_secondary_dynamic_feedback_preserves_user_paths_and_provider_data():
    examples = (
        ("تمت إضافة: ملاحظات.txt", "Added: ملاحظات.txt"),
        ("تم إرفاق: تقرير.pdf", "Attached: تقرير.pdf"),
        ("فشل فحص DeepSeek: HTTP 503", "DeepSeek check failed: HTTP 503"),
        ("تعذر تحميل Windows UIA: pywinauto missing", "Could not load Windows UIA: pywinauto missing"),
        ("حزمة VoiceTuT جاهزة محليًا: C:/VoiceTuT", "VoiceTuT package is ready locally: C:/VoiceTuT"),
        ("تعذر تجهيز المعاينة المعزولة: QtWebEngine missing", "Could not prepare isolated preview: QtWebEngine missing"),
        ("تعذر قراءة المشاريع: PermissionError", "Could not read projects: PermissionError"),
        ("وضع الخصوصية الحالي: private", "Current privacy mode: private"),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic


def test_composer_panel_summaries_translate_labels_but_preserve_memory_and_review_content(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QWidget
    from modules.ui.composer_chips import translate_composer_panel_summary
    from modules.ui.composer_chip_state import ComposerChipState

    app = QApplication.instance() or QApplication([])
    root = QWidget()
    manager = InterfaceLanguageManager(app, root, language="en")

    memory_payload = ComposerChipState().build_memory_payload(
        [{
            "text": "معلومة عربية كتبها المستخدم",
            "source_session": "جلسة فريق العمل",
            "date": "2026-12-16",
            "conflict": False,
            "superseded": False,
        }],
        enabled=True,
    )
    memory_text = translate_composer_panel_summary(
        ComposerChipState.format_memory_summary(memory_payload)
    )
    assert memory_text.startswith("Retrieved 1 item from 1 conversation: ")
    assert "جلسة فريق العمل" in memory_text
    assert "معلومة عربية كتبها المستخدم" in memory_text

    plural_payload = ComposerChipState().build_memory_payload(
        [
            {"text": "first", "source_session": "Session A"},
            {"text": "second", "source_session": "Session B"},
        ],
        enabled=True,
    )
    plural_text = translate_composer_panel_summary(
        ComposerChipState.format_memory_summary(plural_payload)
    )
    assert plural_text.startswith("Retrieved 2 items from 2 conversations: ")

    team_text = translate_composer_panel_summary(
        ComposerChipState.format_team_summary({
            "id": "team-7",
            "status": "جاهز",
            "tasks": [{"role": "باحث", "state": "جاهز", "depends_on": ["a", "b"]}],
            "review_output": "مراجعة عربية من النموذج",
            "note": "ملاحظة كتبها المستخدم",
        })
    )
    assert team_text.startswith("Team team-7 — status: Ready")
    assert "(Dependencies: 2)" in team_text
    assert "Review: مراجعة عربية من النموذج" in team_text
    assert "Note: ملاحظة كتبها المستخدم" in team_text

    provider_text = translate_composer_panel_summary(
        ComposerChipState.format_providers({
            "roles": [
                {"role": "research", "provider": "deepseek", "ready": True},
                {"role": "writer", "provider": "gemini", "ready": False},
            ],
            "allow_cloud": False,
        })
    )
    assert provider_text.startswith("Ready providers: 1 — ready roles: 1/2")
    assert "deepseek" in provider_text and "gemini" in provider_text
    assert "(ready)" in provider_text and "(not ready)" in provider_text
    assert "Privacy mode: local routes only." in provider_text

    manager.set_language("ar")
    root.close()
    app.processEvents()


def test_taskboard_english_snapshot_escapes_dynamic_approval_text(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QWidget
    from modules.ui.taskboard_bridge import format_snapshot

    app = QApplication.instance() or QApplication([])
    root = QWidget()
    manager = InterfaceLanguageManager(app, root, language="en")
    html = format_snapshot({
        "counts": {"running": 2, "completed": 1},
        "pending_approvals": [
            {"action": "<script>alert(1)</script>", "permission": "read&write"}
        ],
        "decisions": [],
        "sources": [{"id": "github-main", "status": "ready"}],
    })
    assert "<b>Tasks</b> — Completed: 1 · Running: 2" in html
    assert "<b>Pending approvals</b>" in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "read&amp;write" in html
    assert "<b>Sources</b> — Ready: 1" in html
    manager.set_language("ar")
    root.close()
    app.processEvents()


def test_legacy_projects_panel_and_windows_status_copy_are_localized():
    assert translate_text("＋ مشروع", "en") == "＋ Project"
    assert translate_text("محادثة عامة", "en") == "General conversation"
    assert translate_text("لا مشاريع بعد — أنشئ مشروعك الأول.", "en") == "No projects yet — create your first project."
    assert translate_text("UI Automation جاهز.", "en") == "UI Automation is ready."
    assert translate_text("لا توجد نوافذ مرئية.", "en") == "No visible windows."
