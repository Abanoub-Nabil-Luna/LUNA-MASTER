"""Regression checks for VEIO's local desktop UI localization."""
from __future__ import annotations

import ast
import os
from pathlib import Path

from modules.ui.localization import (
    EN_TRANSLATIONS,
    apply_language,
    collect_untranslated_arabic,
    translate_text,
)

ROOT = Path(__file__).resolve().parents[1]


def test_core_shell_and_settings_labels_have_english_translations():
    required = (
        "الإعدادات",
        "المحادثة",
        "المشاريع",
        "الذاكرة",
        "الوكلاء",
        "الدراسة",
        "الصوت",
        "الملفات",
        "التطبيقات وSkills",
        "التكاملات وMCP",
        "متجر الإضافات والمكونات",
        "استعادة التصميم السابق",
        "الخصوصية",
        "مستوى الخصوصية",
        "استعادة",
        "حفظ",
        "إلغاء",
    )
    for source in required:
        assert EN_TRANSLATIONS.get(source), source


def test_translate_text_handles_exact_dynamic_and_arabic_restore_cases():
    assert translate_text("محادثة جديدة", "en") == "New chat"
    assert translate_text("محادثة جديدة", "ar") == "محادثة جديدة"
    assert translate_text("untranslated user data", "en") == "untranslated user data"
    assert translate_text(
        "عدد المرفقات الجاهزة: 4", "en"
    ) == "Ready attachments: 4"
    assert translate_text(
        "المزود الحالي: Gemini — اضغط للتغيير", "en"
    ) == "Current provider: Gemini — Click to switch"
    assert translate_text(
        "معلّقة: 2 | مقبولة: 3 | مرفوضة: 1", "en"
    ) == "Pending: 2 | Accepted: 3 | Rejected: 1"


def test_localization_walker_is_lossless_and_only_touches_known_ui_strings():
    localization = (ROOT / "modules/ui/localization.py").read_text(encoding="utf-8")
    for contract in (
        "setProperty(source_key, original)",
        "setProperty(rendered_key, target)",
        "QAbstractButton",
        "QLabel",
        "QTabWidget",
        "QComboBox",
        "QLineEdit",
        "QPlainTextEdit",
        "QMenu",
    ):
        assert contract in localization

    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.localization import apply_language as _apply_ui_language" in main
    assert "PARTIAL_FEATURES.state['ui_language'] = language" in main
    assert "_apply_ui_language(app, language, include_hidden=True)" in main
    assert "_ui_language_refresh_timer.setInterval(1200)" in main


def test_language_toggle_migrates_legacy_ltr_preferences_and_persists_language():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "def _active_ui_language():" in main
    assert "return 'en' if _active_layout_direction() == 'ltr' else 'ar'" in main
    assert "apply_layout_direction('ltr' if _active_ui_language() == 'en' else 'rtl')" in main
    assert "lang_toggle.setText('ع' if language == 'en' else 'EN')" in main


def test_dynamic_translations_do_not_rewrite_user_or_project_content():
    project_name = "VEIO — project created by the user"
    assert translate_text(project_name, "en") == project_name
    model_id = "custom-deepseek-model-01"
    assert translate_text(model_id, "en") == model_id
    filename = "محاضرة_فيزياء_01.pdf"
    assert translate_text(filename, "en") == filename


def test_localization_module_is_syntax_valid_and_has_no_network_client():
    path = ROOT / "modules/ui/localization.py"
    source = path.read_text(encoding="utf-8")
    ast.parse(source, filename=str(path))
    lowered = source.lower()
    assert "urllib.request" not in lowered
    assert "requests." not in lowered
    assert "httpx." not in lowered


def test_untranslated_audit_is_available_for_windows_acceptance_reports():
    assert callable(collect_untranslated_arabic)
    source = (ROOT / "modules/ui/localization.py").read_text(encoding="utf-8")
    assert "def collect_untranslated_arabic(" in source
