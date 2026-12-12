from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ("study_menu", "feature_centers", "integrations_center", "semantic_memory_page"):
    MAIN = MAIN + "\n" + (ROOT / "modules" / "ui" / (_extracted_ui + ".py")).read_text(encoding="utf-8")
EXTENSIONS = (ROOT / "modules" / "ui" / "veio_extensions_center.py").read_text(encoding="utf-8")


def _function_block(source: str, name: str) -> str:
    start = source.index(f"def {name}(")
    next_def = source.find("\ndef ", start + 1)
    return source[start:] if next_def < 0 else source[start:next_def]


def test_features_center_contains_all_four_embedded_group_pages():
    feature_center = _function_block(MAIN, "open_features_center")
    assert "feature_sections.setObjectName('featuresCenterSections')" in feature_center
    assert "feature_sections.addTab(overview_page, 'نظرة عامة والميزات')" in feature_center
    assert "group_page = build_group_page(embedded=True)" in feature_center
    assert "feature_sections.currentChanged.connect(load_feature_group_page)" in feature_center
    assert "loaded_feature_groups = set()" in feature_center
    assert "تُجهّز أدوات المجموعة عند فتح هذا التبويب أول مرة." in feature_center

    for builder in (
        "open_group_one_center",
        "open_group_two_center",
        "open_group_three_center",
        "open_group_four_center",
    ):
        assert f"({builder}," in feature_center

    for index in range(1, 5):
        assert f"feature_sections.setCurrentIndex({index})" in feature_center


def test_each_feature_group_returns_a_widget_when_embedded():
    for name in (
        "open_group_one_center",
        "open_group_two_center",
        "open_group_three_center",
        "open_group_four_center",
    ):
        block = _function_block(MAIN, name)
        assert "embedded=False" in block
        assert "QWidget(window) if embedded else QDialog(window)" in block
        assert "if not embedded:" in block
        assert "dialog.exec()" in block
        assert "return dialog" in block


def test_old_feature_entry_points_route_to_settings_instead_of_a_dialog():
    assert "if not embedded and 'settings_manage_features_page' in globals():" in MAIN
    assert "open_settings_section('features')" in MAIN
    assert "settings_features_button.clicked.connect(lambda: open_settings_section('features'))" in MAIN
    assert "features_button.clicked.connect(lambda: open_settings_section('features'))" in MAIN
    assert "group_one_button.clicked.connect(lambda: open_settings_feature_group(0))" in MAIN
    assert "'skills': lambda: open_settings_section('features')" in MAIN
    assert "def open_settings_feature_group(group_index=0):" in MAIN


def test_integrations_and_plugins_remain_real_embedded_manager_pages():
    assert "settings_manage_integrations_page = open_integrations_center(embedded=True)" in MAIN
    assert "settings_manage_plugins_page = open_extensions_dialog(" in MAIN
    assert "window, EXTENSION_MANAGER, WASM_PLUGIN_RUNTIME, _confirm_plugin_execution, embedded=True" in MAIN
    assert "settings_manage_tabs.addTab(settings_manage_integrations_page, 'التكاملات وMCP')" in MAIN
    assert "settings_manage_tabs.addTab(settings_manage_plugins_page, 'الإضافات والمتجر')" in MAIN
    assert "if not embedded and 'settings_manage_integrations_page' in globals():" in MAIN


def test_embedded_plugins_manager_is_responsive_and_survives_missing_runtime():
    assert "if manager is None:" in EXTENSIONS
    assert "if embedded:" in EXTENSIONS
    assert 'unavailable.setObjectName("veioExtensionsUnavailable")' in EXTENSIONS
    assert "dialog.setMinimumSize(0, 0)" in EXTENSIONS
    assert "QDialog#veioExtensionsCenter, QWidget#veioExtensionsCenter" in EXTENSIONS
    assert "if not embedded:\n        close_button = QPushButton(\"إغلاق\")" in EXTENSIONS
