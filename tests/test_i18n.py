from __future__ import annotations

import ast
import io
import tokenize
from pathlib import Path

import pytest

from modules.ui.i18n import InterfaceLanguageManager, active_language, translate_block, translate_text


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
        QApplication, QComboBox, QLabel, QMainWindow, QMenu, QPlainTextEdit, QPushButton, QToolButton,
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
    command_editor = QPlainTextEdit(body)
    command_editor.setPlainText("درّسني: جسم كتلته 3 كجم")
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
    for widget in (label, button, command_editor, protected_button, protected_label, combo, tabs):
        layout.addWidget(widget)

    manager = InterfaceLanguageManager(app, root, language="en")
    manager.refresh()
    assert active_language() == "en"

    assert label.text() == "Quick overview"
    assert button.text() == "New chat"
    assert protected_label.text() == "مشروع جديد"
    assert protected_button.text() == "محادثة جديدة"
    assert protected_button.toolTip() == "LUNA-notes.pdf — click to remove"
    assert command_editor.toPlainText() == "درّسني: جسم كتلته 3 كجم"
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
    assert command_editor.toPlainText() == "درّسني: جسم كتلته 3 كجم"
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
        "modules/ui/artifact_preview.py",
        "modules/ui/command_palette.py",
        "modules/ui/composer_chips.py",
        "modules/ui/page_actions.py",
        "modules/ui/projects_page.py",
        "modules/ui/settings_slots.py",
        "modules/ui/widgets.py",
        "modules/ui/windows_status.py",
        "modules/ui/improvement_actions.py",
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
        "مرحبًا، أنا لونا. خلّينا نجرّب وضوح الصوت وسرعة الكلام، ونشوف حركة الفم مع الجملة دي.",
        "تم",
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



def test_study_menu_translates_visible_labels_but_keeps_luna_commands_arabic():
    study_menu = (Path(__file__).resolve().parents[1] / "modules" / "ui" / "study_menu.py").read_text(encoding="utf-8")
    assert translate_text("مقارنة مفاهيم", "en") == "Compare concepts"
    assert translate_text("اكتب المفهوم الأول:", "en") == "Enter the first concept:"
    assert translate_text("📖 فهم المادة والمصادر", "en") == "📖 Understand material and sources"
    assert "action = submenu.addAction(label)" in study_menu
    assert "action.triggered.connect(lambda checked=False, value=prompt:" in study_menu
    assert "message_input.setPlainText('درّسني: ' + problem.strip())" in study_menu
    assert "message_input.setPlainText('اسأل من الملف: ' + question.strip())" in study_menu
    assert "message_input.setPlainText('استورد حزمة محتوى')" in study_menu


def test_dynamic_status_blocks_translate_system_labels_but_preserve_free_text():
    memory = translate_block(
        "استُرجع 2 عنصرًا من 1 محادثة: Session-42\n"
        "• [Session-42 2026-12-16] user-written memory content",
        "en",
    )
    assert memory.splitlines()[0] == "Retrieved 2 items from 1 conversations: Session-42"
    assert memory.splitlines()[1] == "• [Session-42 2026-12-16] user-written memory content"

    team = translate_block(
        "الفريق team-42 — الحالة: running",
        "en",
    )
    assert team == "Team team-42 — Status: running"


def test_project_and_windows_detail_blocks_translate_labels_not_user_data():
    project = translate_block(
        "الوصف: My own project description\n"
        "التعليمات: keep this exact instruction\n"
        "المحادثات المرتبطة: 3\n"
        "المرفقات: 2\n"
        "المراجع: 1",
        "en",
    )
    assert project == (
        "Description: My own project description\n"
        "Instructions: keep this exact instruction\n"
        "Linked conversations: 3\n"
        "Attachments: 2\n"
        "References: 1"
    )
    windows = translate_block(
        "UI Automation جاهز.\n"
        "السماح المحلي: مفعّل\n"
        "مهارة فهم الشاشة: مفعّلة\n"
        "الخصوصية: مسموح\n"
        "إيقاف الطوارئ: متوقف",
        "en",
    )
    assert windows == (
        "UI Automation is ready.\n"
        "Local permission: Enabled\n"
        "Screen understanding skill: Enabled\n"
        "Privacy: Allowed\n"
        "Emergency stop: Disabled"
    )


def test_study_commands_and_tts_calibration_phrase_are_not_rewritten():
    for value in (
        "درّسني: جسم كتلته 3 كجم",
        "اسأل من الملف: ما الفكرة الرئيسية؟",
        "استورد حزمة محتوى",
        "مرحبًا، أنا لونا. خلّينا نجرّب وضوح الصوت وسرعة الكلام، ونشوف حركة الفم مع الجملة دي.",
    ):
        assert translate_text(value, "en") == value



def test_extension_previews_translate_labels_but_never_rewrite_source_code():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "ui" / "veio_extensions_center.py").read_text(encoding="utf-8")
    assert "rendered_prefix = _tr(preview_prefix + preview_marker + " in source
    assert "plugin_preview_text.setPlainText(rendered_prefix + source_preview" in source
    assert "_tr(" in source
    assert 'preview_text.setPlainText("\\n".join(rows))' in source
    assert "plugin_preview_text.setPlainText(summary)" in source
    assert "plugin_preview_text.setPlainText(_tr(summary))" not in source


def test_oauth_and_mcp_dynamic_prompts_translate_labels_and_preserve_identifiers():
    consent = translate_block(
        "قبل فتح صفحة تسجيل الدخول، سيُجري VEIO اتصال HTTPS بخادم التطبيق لاكتشاف الأدوات وبدء OAuth 2.1.\n"
        "التطبيق: slack-prod\n"
        "الخادم: https://mcp.example.test\n"
        "الصلاحيات المعلنة: channels:history\n"
        "بعد تسجيل الدخول، ستظل كل أداة تحتاج موافقة VEIO المركزية عند استخدامها.",
        "en",
    )
    assert consent.splitlines()[0].startswith("Before opening the sign-in page")
    assert consent.splitlines()[1] == "Application: slack-prod"
    assert consent.splitlines()[2] == "Server: https://mcp.example.test"
    assert consent.splitlines()[3] == "Declared permissions: channels:history"
    assert consent.splitlines()[4] == "After sign-in, every tool will still require central VEIO approval when used."
    assert "slack-prod" in consent
    assert "https://mcp.example.test" in consent
    assert "channels:history" in consent


def test_long_github_and_google_setup_instructions_are_localized():
    github_copy = (
        "VEIO يحتوي بالفعل على عميل GitHub أصلي للقراءة فقط: معلومات المستودعات، قضايا وPull Requests، "
        "استعراض المجلدات وقراءة الملفات النصية.\n\n"
        "للتفعيل، أنشئ Fine-grained Personal Access Token بصلاحيات قراءة فقط "
        "(Metadata وContents وIssues وPull requests)، ثم احفظه باسم GITHUB_TOKEN "
        "في ملف .env قبل تشغيل VEIO. لا تضع المفتاح هنا أو داخل integrations.json.\n\n"
        "هل تفتح صفحة إنشاء Fine-grained token؟"
    )
    rendered = translate_text(github_copy, "en")
    assert "read-only native GitHub client" in rendered
    assert "GITHUB_TOKEN" in rendered
    assert "integrations.json" in rendered
    assert translate_text(rendered, "ar") == github_copy

    from modules.ui.i18n import translate_block
    rendered_block = translate_block(github_copy, "en")
    assert "read-only native GitHub client" in rendered_block
    assert "GITHUB_TOKEN" in rendered_block
    assert "integrations.json" in rendered_block
    assert translate_block(rendered_block, "ar") == github_copy



def test_dynamic_segment_prefix_contract_contains_only_strings():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "ui" / "i18n.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    assignment = next(
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "_DYNAMIC_SEGMENT_PREFIXES" for target in node.targets)
    )
    prefixes = ast.literal_eval(assignment.value)
    assert prefixes
    assert all(isinstance(prefix, str) and prefix for prefix in prefixes)
    assert len(prefixes) == len(set(prefixes))
    assert "undefined" not in source


def test_dynamic_status_prefixes_translate_in_both_directions():
    pairs = (
        ("الوصف: A user-owned description", "Description: A user-owned description"),
        ("اسم المهارة: local-skill", "Skill name: local-skill"),
        ("التطبيق: slack-prod", "Application: slack-prod"),
        ("الخادم: https://mcp.example.test", "Server: https://mcp.example.test"),
        ("فشل الاتصال؛ راجع العنوان ومفتاح API وسجل الخادم.", "Connection failed; check the endpoint, API key and server log."),
    )
    for arabic, english in pairs:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic



def test_projects_and_memory_panels_translate_labels_not_user_owned_text(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QFrame, QLabel
    from modules.ui.projects_page import ProjectsPageController
    from modules.ui.composer_chips import update_memory_panel, update_team_panel

    app = QApplication.instance() or QApplication([])
    root = QFrame()
    manager = InterfaceLanguageManager(app, root, language="en")

    detail = ProjectsPageController.format_detail({
        "name": "Project label sample",
        "status": "active",
        "description": "التعليمات: This is user-authored description text and must remain unchanged.",
        "instructions": "الوصف: This is also user-authored project text.",
        "conversation_ids": ["chat-1"],
        "attachments": ["file-1"],
        "links": ["ref-1"],
        "updated_at": "2026-12-16 20:00",
    })
    assert "Description: التعليمات: This is user-authored description text and must remain unchanged." in detail
    assert "Instructions: الوصف: This is also user-authored project text." in detail
    assert "Linked conversations: 1" in detail

    memory_body = QLabel(root)
    memory_body.setObjectName("memoryPanelBody")
    memory_payload = {
        "enabled": True,
        "sources": ["Session-42"],
        "items": [{
            "source_session": "Session-42",
            "date": "2026-12-16",
            "text": "الوصف: this remembered user content must remain unchanged",
            "conflict": False,
            "superseded": False,
        }],
        "conflicts": [],
    }
    update_memory_panel(root, memory_payload)
    memory_text = memory_body.text()
    assert memory_body.textFormat() == Qt.TextFormat.PlainText
    assert memory_text.startswith("Retrieved 1 item from 1 conversation: Session-42")
    assert "الوصف: this remembered user content must remain unchanged" in memory_text

    plural_payload = dict(memory_payload)
    plural_payload["items"] = memory_payload["items"] * 2
    plural_payload["sources"] = ["Session-42", "Session-43"]
    update_memory_panel(root, plural_payload)
    assert memory_body.text().startswith("Retrieved 2 items from 2 conversations: ")

    team_body = QLabel(root)
    team_body.setObjectName("teamPanelBody")
    team_payload = {
        "id": "team-42",
        "status": "running",
        "tasks": [{
            "role": "planner",
            "state": "queued",
            "depends_on": ["task-1"],
        }],
        "review_output": "الوصف: reviewer-authored text must remain unchanged",
        "note": "التعليمات: provider note must remain unchanged",
    }
    update_team_panel(root, team_payload)
    team_text = team_body.text()
    assert team_body.textFormat() == Qt.TextFormat.PlainText
    assert team_text.splitlines()[0] == "Team team-42 — Status: running"
    assert "planner — queued (Dependencies: 1)" in team_text
    assert "الوصف: reviewer-authored text must remain unchanged" in team_text
    assert "التعليمات: provider note must remain unchanged" in team_text

    manager.set_language("ar")
    root.close()
    app.processEvents()



def test_all_dynamic_translation_tables_have_valid_pair_contracts():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "ui" / "i18n.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for name in ("_DYNAMIC_PREFIX_TRANSLATIONS", "_DYNAMIC_SEGMENT_TRANSLATIONS"):
        assignment = next(
            node for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)
        )
        pairs = ast.literal_eval(assignment.value)
        assert pairs
        assert all(
            isinstance(pair, tuple) and len(pair) == 2
            and all(isinstance(part, str) and part for part in pair)
            for pair in pairs
        )
        assert len(pairs) == len(set(pairs))


def test_windows_uia_machine_json_keys_remain_stable_in_english_ui():
    root = Path(__file__).resolve().parents[1]
    source = (root / "modules" / "ui" / "windows_status.py").read_text(encoding="utf-8")
    assert "{'العنوان': str(row.get('title', ''))[:140]," in source
    assert "'نوع النافذة': str(row.get('control_type', ''))[:40]" in source
    assert "translate_text('العنوان', active_language())" not in source
    assert "translate_text('نوع النافذة', active_language())" not in source



def test_feature_center_group_five_and_governance_descriptions_are_bilingual():
    feature_source = (
        Path(__file__).resolve().parents[1] / "modules" / "ui" / "feature_centers.py"
    ).read_text(encoding="utf-8")
    required_copy = (
        "المجموعة الخامسة: المرونة والقياس — 8 ميزات",
        "المجموعة السادسة: الحوكمة والتعلم — 16 ميزة",
        "خدمات حوكمة وتعلّم محلية: الحماية الحرارية، التعلّم من التصحيحات، أسباب القرارات، علاقات الملفات، جلسات العمل، التوثيق التلقائي، التنبؤ بالأوامر، الأهداف طويلة المدى، التطور بالنتائج، كشف التهديدات، حارس سلسلة التوريد، حوكمة الخصوصية، مدرّب المهارات، كاشف التراجع، الاختبار العدائي، وتفسير الأداء. كل شيء داخل مجلد المشروع وبدون تنفيذ تلقائي.",
        "المجموعات الأولى والثانية والثالثة والرابعة والخامسة والسادسة والسابعة والثامنة والتاسعة والعاشرة والقدرات الإضافية مدمجة في مركز واحد. يمكنك إيقاف أي مجموعة أو كل ميزة على حدة؛ إيقاف مجموعة لا يحذف إعداداتها أو بياناتها.",
    )
    for value in required_copy:
        assert value in feature_source
        assert translate_text(value, "en") != value



def test_taskboard_snapshot_localizes_headings_and_escapes_dynamic_values(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QWidget
    from modules.ui.taskboard_bridge import format_snapshot

    app = QApplication.instance() or QApplication([])
    root = QWidget()
    manager = InterfaceLanguageManager(app, root, language="en")
    snapshot = {
        "counts": {"running": 2, "completed": 1},
        "pending_approvals": [
            {"action": "<script>alert(1)</script>", "permission": "read&write"}
        ],
        "decisions": [{"decision": "قرار كتبته آلية أخرى"}],
        "sources": [{"id": "github-main", "status": "ready"}],
    }
    html = format_snapshot(snapshot)
    assert "<b>Tasks</b> — Completed: 1 · Running: 2" in html
    assert "<b>Pending approvals</b>" in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "read&amp;write" in html
    assert "<b>Latest proactive decisions</b>" in html
    assert "قرار كتبته آلية أخرى" in html
    assert "<b>Sources</b> — Ready: 1" in html
    assert "github-main" in html

    manager.set_language("ar")
    arabic = format_snapshot(snapshot)
    assert "<b>المهام</b>" in arabic
    assert "github-main" in arabic
    root.close()
    app.processEvents()


def test_taskboard_source_setup_states_are_localized_without_changing_source_ids():
    assert translate_text("يحتاج إعدادًا", "en") == "Setup required"
    assert translate_text("لم يُستقصأ بعد", "en") == "Not polled yet"
    assert translate_text("جاهز", "en") == "Ready"
    assert translate_text("خطأ", "en") == "Error"
    assert translate_text("failed", "en") == "Failed"
    assert translate_text("github-main", "en") == "github-main"



def test_dynamic_ui_counters_translate_with_correct_singular_plural_and_reverse():
    assert translate_text("١ محادثة محفوظة", "en") == "1 saved conversation"
    assert translate_text("٣ محادثة محفوظة", "en") == "3 saved conversations"
    assert translate_text("1 saved conversation", "ar") == "١ محادثة محفوظة"
    assert translate_text("3 saved conversations", "ar") == "٣ محادثة محفوظة"

    assert translate_text("١ مشروع", "en") == "1 project"
    assert translate_text("٣ مشروع", "en") == "3 projects"
    assert translate_text("1 project", "ar") == "١ مشروع"
    assert translate_text("3 projects", "ar") == "٣ مشروع"

    assert translate_text("تم حفظ 1 حالة تقييم.", "en") == "Saved 1 evaluation case."
    assert translate_text("تم حفظ 4 حالة تقييم.", "en") == "Saved 4 evaluation cases."
    assert translate_text("Saved 1 evaluation case.", "ar") == "تم حفظ 1 حالة تقييم."
    assert translate_text("Saved 4 evaluation cases.", "ar") == "تم حفظ 4 حالة تقييم."

    assert translate_text("1 مهارة متاحة في سجل LUNA.", "en") == "1 skill available in the LUNA registry."
    assert translate_text("3 مهارة متاحة في سجل LUNA.", "en") == "3 skills available in the LUNA registry."
    assert translate_text("1 skill available in the LUNA registry.", "ar") == "1 مهارة متاحة في سجل LUNA."
    assert translate_text("3 skills available in the LUNA registry.", "ar") == "3 مهارة متاحة في سجل LUNA."

    assert translate_text(
        "1 خادم محفوظ؛ لا يعني ذلك أنه متصل حاليًا.", "en"
    ) == "1 saved server; this does not mean it is currently connected."
    assert translate_text(
        "5 خادم محفوظ؛ لا يعني ذلك أنه متصل حاليًا.", "en"
    ) == "5 saved servers; this does not mean it is currently connected."
    assert translate_text(
        "5 saved servers; this does not mean it is currently connected.", "ar"
    ) == "5 خادم محفوظ؛ لا يعني ذلك أنه متصل حاليًا."

    assert translate_text(
        "1 saved server; this does not mean it is currently connected.", "ar"
    ) == "1 خادم محفوظ؛ لا يعني ذلك أنه متصل حاليًا."


def test_dynamic_error_copy_translates_prefix_and_suffix_without_touching_identifiers():
    cases = (
        ("تعذّر إنشاء المشروع:\nPermissionError", "Could not create project:\nPermissionError"),
        ("تعذّر الحفظ:\nOSError", "Could not save:\nOSError"),
        ("تعذّرت إضافة بعض الملفات:\nPermissionError", "Could not add some files:\nPermissionError"),
        (
            "الرابط غير صالح أو تعذرت إضافته:\nValueError",
            "The link is invalid or could not be added:\nValueError",
        ),
        ("لم يُحذف المشروع:\nPermissionError", "Project was not deleted:\nPermissionError"),
        (
            "تعذر تحميل متجر المهارات والإضافات (ImportError).",
            "Could not load the skills and extensions store (ImportError).",
        ),
        (
            "تعذر تنفيذ العملية: RuntimeError",
            "Could not perform the operation: RuntimeError",
        ),
        (
            "تعذر تحديث قائمة النواتج: TypeError",
            "Could not refresh the artifact list: TypeError",
        ),
        (
            "تعذر تجهيز المعاينة المعزولة: QtWebEngine",
            "Could not prepare the isolated preview: QtWebEngine",
        ),
        (
            "تم حفظ المفتاح مشفرًا واختيار deepseek-chat. لم يتم تنفيذ طلب API تلقائي.",
            "The key was saved encrypted and the selected model is deepseek-chat. No API request was made automatically.",
        ),
        (
            "أدخل Client ID وClient Secret أول مرة. إذا سبق حفظهما فلا يلزم إدخالهما مجددًا.",
            "Enter Client ID and Client Secret the first time. If these values are already saved, they do not need to be entered again.",
        ),
        (
            "Notes: الخدمة غير متاحة في جلسة التشغيل الحالية.",
            "Notes: service is unavailable in the current runtime session.",
        ),
        (
            "الخطوة التالية: أكمل مراجعة الفيزياء",
            "Next step: أكمل مراجعة الفيزياء",
        ),
        (
            "أدخل عنوانًا عشوائيًا لهذا الحوار",
            "أدخل عنوانًا عشوائيًا لهذا الحوار",
        ),
    )
    for arabic, english in cases:
        assert translate_text(arabic, "en") == english

    assert translate_text(
        "The key was saved encrypted and the selected model is deepseek-chat. No API request was made automatically.",
        "ar",
    ) == "تم حفظ المفتاح مشفرًا واختيار deepseek-chat. لم يتم تنفيذ طلب API تلقائي."
    assert translate_text(
        "Enter Client ID and Client Secret the first time. If these values are already saved, they do not need to be entered again.",
        "ar",
    ) == "أدخل Client ID وClient Secret أول مرة. إذا سبق حفظهما فلا يلزم إدخالهما مجددًا."


def test_remaining_static_labels_in_apps_projects_and_taskboard_are_bilingual():
    examples = (
        ("يجب أن تكون المدخلات كائن JSON يبدأ بـ {}.", "The input must be a JSON object beginning with {}."),
        ("إخفاء لوحة المهام", "Hide task board"),
        ("مرآة عرض فقط — القرار والموافقة عبر البوابة المركزية", "Read-only mirror — decisions and approvals go through the central gate"),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic



def test_main_shell_dialog_and_vision_copy_are_bilingual():
    examples = (
        ("انتظر انتهاء الرد الحالي قبل تغيير المشروع.", "Wait for the current response to finish before changing projects."),
        ("إعادة تسمية", "Rename"),
        ("اسم المحادثة:", "Conversation name:"),
        ("اختيار صورة لتحليلها", "Choose an image to analyze"),
        (
            "الصور (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif)",
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif)",
        ),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic


def test_main_provider_status_translates_labels_without_touching_provider_or_model_ids():
    status = (
        "المزود: DeepSeek  ·  النموذج: deepseek-chat  ·  يحتاج DEEPSEEK_API_KEY"
    )
    assert translate_text(status, "en") == (
        "Provider: DeepSeek  ·  Model: deepseek-chat  ·  Needs DEEPSEEK_API_KEY"
    )
    assert translate_text(
        "المزود: Ollama  ·  النموذج: llama3.2  ·  يحتاج تشغيل Ollama محليًا", "en"
    ) == "Provider: Ollama  ·  Model: llama3.2  ·  Needs Ollama running locally"



def test_remaining_main_settings_explanations_are_bilingual_and_reversible():
    examples = (
        (
            "خطة متعددة الخطوات اختيارية — كل سطر: اسم الخطوة | الإجراء | نص البحث\nالإجراءات: system.status, runtime.snapshot, memory.search, knowledge.search",
            "Optional multi-step plan — one line per step: step name | action | search text\nActions: system.status, runtime.snapshot, memory.search, knowledge.search",
        ),
        (
            "خيار متقدم وثقيل نسبيًا: يحاذي صوت VoiceTuT المحلي مع النص باستخدام WhisperX ونموذج العربية الموجود في الكاش فقط، دون تنزيل تلقائي. يلزم توفر ملفات Punkt محليًا. المسار الاختياري: LOKY_WHISPERX_ALIGN_MODEL_DIR.",
            "Advanced and relatively resource-intensive option: aligns local VoiceTuT audio with text using WhisperX and the Arabic model already in the cache only; no automatic download is performed. Local Punkt files are required. Optional path: LOKY_WHISPERX_ALIGN_MODEL_DIR.",
        ),
        (
            "ستة مجسمات Procedural محلية خفيفة في عارض TalkingHead فقط: هاتف، تابلت، كوب، قلم، مؤشر ليزر وكارت عرض. يلزم تفعيل الميزة، وكل إمساك أو نقل لليد يحتاج موافقة مستقلة. القبضة والـIK يحتاجان معايرة بصرية على موديل LUNA النهائي.",
            "Six lightweight local procedural props in the TalkingHead viewer only: phone, tablet, cup, pen, laser pointer and presentation card. The feature must be enabled, and every grasp or hand transfer requires separate approval. Grip and IK still need visual calibration on the final LUNA model.",
        ),
        (
            "تُقرأ عناصر الواجهة محليًا دون التقاط صور. لكن النص المستخرج قد يدخل في طلب النموذج لدى مزوّد الذكاء الاصطناعي المختار عند تنفيذ المهمة. يلزم تفعيل مهارة «فهم الشاشة» أيضًا. أفعال النقر والكتابة تحتاج تأكيدًا وبوابة app_control.",
            "UI elements are read locally without taking screenshots. However, extracted text may be included in a request to the selected AI provider when a task is run. The Screen Understanding skill must also be enabled. Click and typing actions require confirmation and the app_control gate.",
        ),
        (
            "متوقفة افتراضيًا. عند تفعيلها تُحفظ رسائلك في الذاكرة الدلالية المُهيأة داخل VEIO ويُسترجع السياق تلقائيًا. إيقافها يوقف الحفظ والاسترجاع الآليين ولا يحذف الذكريات السابقة. الحفظ الصريح بقول «احفظ في ذاكرة...» يظل منفصلًا.",
            "Disabled by default. When enabled, your messages are saved to the semantic memory configured inside VEIO and context is retrieved automatically. Disabling it stops automatic saving and retrieval but does not delete existing memories. Explicit saving by saying “save to memory...” remains separate.",
        ),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic



def test_feature_groups_nine_to_thirteen_and_voice_tut_notes_are_bilingual():
    examples = (
        (
            "أنوية محلية صريحة لميزات مؤجلة كان يُظن أنها تحتاج LLM: التفكير متعدد الطبقات ببوابة مراجعة، الوعي المعرفي مع تخفيض الصدق، فهم السياق الخفي، مولّد الفرضيات، كاشف الفجوات المعرفية، استخراج المعرفة بفهرس محلي، مختبر قياس ذكي بقواعد حتمية، محاكاة طويلة المدى، تقييم المهارات بالمعايرة، ونواة تنفيذ المهام مع المحاولات والتعويض. كل شيء محلي وبلا شبكة ولا كود خارجي.",
            "Explicit local cores for deferred features previously thought to require an LLM: multi-layer reasoning with a review gate, epistemic awareness with truthfulness attenuation, hidden-context understanding, a hypothesis generator, a knowledge-gap detector, knowledge extraction with a local index, a smart measurement lab using deterministic rules, long-horizon simulation, calibrated skill assessment, and a task-execution core with retries and compensation. Everything runs locally with no network or external code.",
        ),
        (
            "مختبرات وخطط محلية صادقة لميزات كانت تحتاج جهازًا أو نماذج: منشئ أتمتة غير دائري، مسجّل جلسات مع خطة إعادة تشغيل، مخطط نوافذ وشاشات، مولّد واجهات قوالبية، تعاون محلي بخطة مزامنة، دمج حواس موزون، استوديو صوت كخطة مونتاج، حساب جودة نطق نصي، سرد صوتي كخطة توقيت، مؤثرات صوتية كخطط متحقّقة، تحقيق رقمي على السجلات المُمرَّرة، مدير حياة رقمية بموافقة بشرية، محفظة مشاريع، مختبر إضافات بلا تحميل كود، ومساحة عمل مشتركة. كل شيء داخلي وبلا شبكة ولا كود خارجي.",
            "Honest local labs and plans for features that previously needed devices or models: a non-circular automation builder, a session recorder with a replay plan, a window and screen planner, a template-based interface generator, local collaboration with a sync plan, weighted sensor fusion, an audio studio as an editing plan, text-based pronunciation-quality calculation, audio narration as a timing plan, verified sound-effect plans, digital forensics on supplied logs, a human-approved digital-life manager, a project portfolio, an extension lab that does not load code, and a shared workspace. Everything stays internal with no network or external code.",
        ),
        (
            "طبقة الربط التي تجمع خدمات لونا المستقلة في عقل واحد قابل للاستخدام من هنا: مقياس ثقة للأدلّة، تعلّم تصحيحات، سجل قرارات بنتائجها، حوار حسب الموقف، فروع تجارب، ذاكرة علاقات ملفات، كشف اعتماديات خفية، مركز إشعارات بساعات هدوء، حلول متوازية منسّقة، مدير إصدارات ببوابة جاهزية، تقييم مهارات، وإدراك زمني لتوقيت الخطوات. كل شيء داخلي وبلا شبكة وبلا كود خارجي، والمكوّنات تتعاون مع بعضها في حزم جاهزة.",
            "A connection layer that brings LUNA's independent services into one usable system: evidence confidence scoring, learning from corrections, a decision log with outcomes, context-aware dialogue, experiment branches, file-relationship memory, hidden-dependency detection, a notification center with quiet hours, coordinated parallel solutions, a release manager with a readiness gate, skill assessment, and temporal awareness for step timing. Everything stays internal with no network or external code, and components work together in ready-made bundles.",
        ),
        (
            "نوى محلية حقيقية تعمل على بيانات جهازك (اللابتوب): تقطيع طاقة المايك وقواعد أوامر صوتية، فهم أخطاء نص الشاشة، إدارة الأجهزة الطرفية بتتفاوض صريح، شبكة إشغال للغرفة من قراءات المسافة ومسارات آمنة، دمج إشارات الكاميرا مع الكلام في نية واحدة، وحاسبات إلكترونية حتمية. كل شيء داخلي وبلا شبكة، والتشغيل الفعلي على العتاد يبقى خطة صادقة تنتظر طبقة التنفيذ على جهازك.",
            "Real local cores that operate on your laptop's device data: microphone-energy segmentation and voice-command rules, screen-text error understanding, explicit negotiation for peripheral-device management, a room-occupancy grid built from distance readings and safe routes, camera-and-speech signal fusion into one intent, and deterministic electronic calculators. Everything stays local without network access; actual hardware operation remains a plan pending the device-side execution layer.",
        ),
        (
            "نوى محلية صادقة مكملة لقدرات لونا الحالية (بدون تكرار أي قدرة موجودة): دفتر تراجع واستعادة ملفات بلقطات آمنة، مخطط يوم بالموعد النهائي والأولوية وكتل تركيز، تشخيص سببي على رسم أسباب ثابت، وتنبؤ مخاطر باتجاه خطي على قراءات جهازك. كل شيء داخلي وبلا شبكة، والتنفيذ الفعلي على الملفات يبقى داخل مجلد مسموح تمرّره أنت.",
            "Honest local cores that complement LUNA's existing capabilities without duplication: a file rollback and recovery notebook with safe snapshots, a daily planner using deadlines, priorities and focus blocks, causal diagnosis on a fixed cause graph, and linear risk prediction from your device readings. Everything stays internal without network access; actual file operations remain within a folder you explicitly allow.",
        ),
        (
            "نوى محلية صادقة مكملة لقدرات لونا الحالية (بدون تكرار أي قدرة موجودة): أرشفة ذكية بوسوم وبصمات SHA-256 واكتشاف التكرارات، إدارة حقوق مصادر التعلم (اقتباس/تضمين/إعادة نشر)، دفتر إثبات إنجاز المهام بالأدلة، استقلالية تدريجية آمنة ترتفع بالنجاح وتنخفض بالأخطاء، استنتاج عبر حالات الخبرة المتشابهة، ومختبر قياس قدرات بخط أساس محلي. كل شيء داخلي وبلا شبكة.",
            "Honest local cores that complement LUNA's current capabilities without duplication: smart archiving with tags, SHA-256 hashes and duplicate detection; learning-source rights management (quote, embed, republish); an evidence-based task-completion ledger; safe gradual autonomy that increases with success and decreases with errors; inference through similar experience cases; and a capability measurement lab with a local baseline. Everything stays internal and network-free.",
        ),
        (
            "VoiceTuT هو محرك اللهجة المصرية محليًا. الأوزان المنشورة حوالي 2.47GB، ولا يتم تنزيلها تلقائيًا. اختر مجلد checkpoint موجودًا يحتوي model.safetensors وreference_speakers/references.json. على الأجهزة محدودة الذاكرة قد يكون توليد الصوت بطيئًا أو غير متاح.",
            "VoiceTuT is the local Egyptian-Arabic voice engine. Published weights are about 2.47 GB and are not downloaded automatically. Choose an existing checkpoint folder containing model.safetensors and reference_speakers/references.json. On memory-limited devices, speech generation may be slow or unavailable.",
        ),
    )
    for arabic, english in examples:
        assert translate_text(arabic, "en") == english
        assert translate_text(english, "ar") == arabic



def test_feature_center_group_five_and_six_titles_and_status_notes_are_bilingual():
    assert translate_text("المجموعة الخامسة: المرونة والقياس — 8 ميزات", "en") == (
        "Group 5: Resilience and measurement — 8 features"
    )
    assert translate_text("المجموعة السادسة: الحوكمة والتعلم — 16 ميزة", "en") == (
        "Group 6: Governance and learning — 16 features"
    )
    assert translate_text(
        "Group 5: Resilience and measurement — 8 features", "ar"
    ) == "المجموعة الخامسة: المرونة والقياس — 8 ميزات"
    assert translate_text(
        "Group 6: Governance and learning — 16 features", "ar"
    ) == "المجموعة السادسة: الحوكمة والتعلم — 16 ميزة"

    assert translate_text(
        "3 features\nالتفعيل يحفظ اختيارك؛ المهارات التي تحتاج مكونات خارجية لن تعمل قبل تثبيتها وإعدادها.",
        "en",
    ) == (
        "3 features\nEnabling saves your choice; skills that require external components "
        "will not work until those components are installed and configured."
    )
    assert translate_text(
        "3 features\nEnabling saves your choice; skills that require external components "
        "will not work until those components are installed and configured.",
        "ar",
    ) == (
        "3 features\nالتفعيل يحفظ اختيارك؛ المهارات التي تحتاج مكونات خارجية لن تعمل قبل تثبيتها وإعدادها."
    )



def test_new_csv_and_local_plugin_reports_translate_labels_not_user_values(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QWidget
    from modules.ui.local_data_analysis_ui import (
        format_correlations,
        format_data_analysis_error,
        format_distribution,
        format_group_compare,
    )
    from modules.ui.local_plugin_discovery import format_discovery
    from modules.ui.last_call_display import format_last_call

    app = QApplication.instance() or QApplication([])
    root = QWidget()
    manager = InterfaceLanguageManager(app, root, language="en")

    distribution = format_distribution({
        "column": "الوصف: Revenue (USD)",
        "n": 4,
        "min": 1,
        "max": 8,
        "mean": 4.5,
        "median": 4.0,
        "quantiles": {"Q1": 2, "Q2": 4, "Q3": 7},
        "histogram": [{"bin": "1–4", "count": 2}, {"bin": "5–8", "count": 2}],
        "truncated": True,
        "privacy": "تجميعات فقط؛ لا صفوف مصدر تُرجَع.",
    })
    assert "Column: الوصف: Revenue (USD) — Numeric values: 4" in distribution
    assert "Min: 1 · Max: 8 · Mean: 4.5 · Median: 4.0" in distribution
    assert "Quartiles: Q1=2 · Q2=4 · Q3=7" in distribution
    assert "Note: the sample was truncated" in distribution
    assert "Aggregates only; no source rows are returned." in distribution

    correlations = format_correlations({
        "file": "مبيعات.csv",
        "rows_analyzed": 20,
        "pairs": [{
            "a": "customer_age",
            "b": "Revenue",
            "pearson_r": 0.82,
            "strength": "strong",
            "n": 20,
        }],
        "note": "الارتباط لا يعني السببية؛ القيم الحقيقية فقط دخلت الحساب.",
    })
    assert "File: مبيعات.csv — Rows analyzed: 20" in correlations
    assert "(Strong)" in correlations
    assert "Correlation does not imply causation" in correlations

    groups = format_group_compare({
        "group_column": "Region",
        "value_column": "Revenue",
        "rows_analyzed": 2,
        "groups": [{
            "group": "المنطقة أ",
            "count": 2,
            "mean": 4,
            "median": 4,
            "min": 1,
            "max": 7,
        }],
        "privacy": "إحصاءات المجموعات فقط؛ لا قيم صفوف فردية تُرجَع.",
    })
    assert "Groups by “Region” on “Revenue” — Rows: 2" in groups
    assert "المنطقة أ: Count=2 · Mean=4 · Median=4 · Range=[1, 7]" in groups
    assert "Group statistics only; no individual row values are returned." in groups

    assert format_data_analysis_error("العمود غير موجود: Revenue") == "Column not found: Revenue"
    assert format_data_analysis_error("العمود يحتاج 5 قيم رقمية على الأقل للتوزيع.") == (
        "The column needs at least 5 numeric values for distribution."
    )
    assert format_data_analysis_error("خطأ غير معروف من المحلل") == "خطأ غير معروف من المحلل"
    assert format_data_analysis_error(
        "عدد المجموعات يتجاوز الحد (20). صغّر البيانات أو حدد لاحقًا."
    ) == "Number of groups exceeds the limit (20). Reduce the data or narrow the selection."

    discovery = format_discovery({
        "discovered": [{
            "id": "local-plugin-01",
            "name": "إضافة محلية",
            "version": "1.2",
            "path": r"C:\\plugins\\local",
        }],
        "skipped": [{
            "path": r"C:\\plugins\\blocked",
            "reason": "مجلد غير موثوق",
        }],
    })
    assert "local-plugin-01 — إضافة محلية version 1.2" in discovery
    assert r"C:\\plugins\\local" in discovery
    assert "Skipped " in discovery and "مجلد غير موثوق" in discovery
    assert "The preview does not install" in discovery

    last_call = format_last_call(
        {"provider": "DeepSeek", "model": "deepseek-chat", "total_seconds": 2.5, "fallback_used": False},
        {"status": "ok", "cost_usd": 0.0012, "approximate": True},
    )
    assert "Last call: DeepSeek/deepseek-chat" in last_call
    assert "2.5s" in last_call
    assert "Estimated cost ≈0.0012$ (Approximate)" in last_call

    manager.set_language("ar")
    reverse_privacy = format_group_compare({
        "group_column": "Region",
        "value_column": "Revenue",
        "rows_analyzed": 1,
        "groups": [],
        "privacy": "Group statistics only; no individual row values are returned.",
    })
    assert reverse_privacy.endswith("إحصاءات المجموعات فقط؛ لا قيم صفوف فردية تُرجَع.")
    assert format_data_analysis_error(
        "The column needs at least 5 numeric values for distribution."
    ) == "العمود يحتاج 5 قيم رقمية على الأقل للتوزيع."

    root.close()
    app.processEvents()


def test_new_observability_and_workflow_builder_ui_is_bilingual(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    import sys
    from pathlib import Path
    from PySide6.QtWidgets import QApplication, QLabel, QWidget
    core_path = str(Path(__file__).resolve().parents[1] / "modules" / "core")
    if core_path not in sys.path:
        sys.path.insert(0, core_path)
    from modules.ui.observability_panel import ObservabilityCard
    from modules.ui.workflow_builder import TRIGGER_MANUAL, WorkflowBuilderPanel, format_preview

    app = QApplication.instance() or QApplication([])
    root = QWidget()
    manager = InterfaceLanguageManager(app, root, language="en")

    card = ObservabilityCard(root)
    card.set_snapshot({
        "boot_seconds": 2.5,
        "page_events_total": 2,
        "slowest_page": {"page": "chat", "seconds": 4.0},
        "resources": {
            "available": True,
            "health": {
                "cpu_percent": 15.0,
                "memory": {"used_bytes": 1024 * 1024, "total_bytes": 4 * 1024 * 1024, "percent": 25.0},
            },
        },
        "anomalies": [],
    })
    assert card.findChild(QLabel, "cardTitle").text() == "Monitoring and system status"
    assert card.boot_label.text() == "Uptime: 2.5 s"
    assert card.cpu_label.text() == "CPU: 15.0%"
    assert card.ram_label.text().startswith("Memory: 1.0 MB / 4.0 MB")
    assert card.pages_label.text() == "Pages: 2 loads — slowest: chat 4.0 s"
    assert card.no_anomaly_label.text() == "No anomalies detected currently."
    card.set_snapshot({
        "boot_seconds": 2.5,
        "page_events_total": 2,
        "resources": {"available": False},
        "anomalies": [{"note": "صفحة chat تجاوزت 11.2 ثوانٍ.", "kind": "slow_page"}],
    })
    assert card.anomaly_count() == 1
    assert card.anomaly_row(0).text() == "⚠ Page chat exceeded 11.2 seconds."

    preview = format_preview({
        "ok": True,
        "trigger": TRIGGER_MANUAL,
        "name": "User plan",
        "preview": [{"step": "step_1", "action": "log", "params": {"message": "keep this"}}],
    })
    assert "Trigger: Manual — run by user command — Plan: User plan" in preview
    assert "log" in preview and '"message": "keep this"' in preview

    validation = format_preview({
        "ok": False,
        "errors": [
            "معرّف خطة مكرر: wf-42",
            "الخطوة 2 يجب أن تكون كائنًا.",
            "فعل غير مسموح في الخطوة s1: delete_file",
            "رسالة فنية غير معروفة يجب أن تبقى كما هي",
        ],
    })
    assert "Duplicate plan ID: wf-42" in validation
    assert "Step 2 must be an object." in validation
    assert "Disallowed action in step s1: delete_file" in validation
    assert "رسالة فنية غير معروفة يجب أن تبقى كما هي" in validation
    assert translate_text("الخطوة التي كتبها المستخدم", "en") == "الخطوة التي كتبها المستخدم"

    panel = WorkflowBuilderPanel(object(), ["log"], root)
    assert panel.name_edit.placeholderText() == "Plan name (required)"
    assert panel.trigger_combo.itemText(0) == "Manual — run by user command"
    assert panel.preview_button.text() == "▶ Preview before execution"
    panel.add_step({"step_id": "step_1", "action": "log", "params": {}})
    assert "Added step “step_1”" in panel.status_label.text()
    assert "0 params)" in panel.steps_list.item(0).text()

    manager.set_language("ar")
    root.close()
    app.processEvents()
