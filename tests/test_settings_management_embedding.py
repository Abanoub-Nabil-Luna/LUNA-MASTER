from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
from main_source import main_source as _main_source
MAIN = _main_source()
EXTENSIONS = (ROOT / "modules" / "ui" / "veio_extensions_center.py").read_text(encoding="utf-8")
SETTINGS_SLOTS = (ROOT / "modules" / "ui" / "settings_slots.py").read_text(encoding="utf-8")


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


def test_integrations_and_unified_apps_page_are_embedded_manager_pages():
    apps = (ROOT / "modules" / "ui" / "veio_apps_center.py").read_text(encoding="utf-8")
    assert "settings_manage_integrations_page = open_integrations_center(embedded=True)" in MAIN
    assert "settings_manage_apps_page = open_apps_center(" in MAIN
    assert "settings_manage_tabs.addTab(settings_manage_apps_page, 'التطبيقات وSkills')" in MAIN
    assert "manager=EXTENSION_MANAGER" in MAIN
    assert "credential_store=APP_CREDENTIAL_STORE" in MAIN
    assert "authorize_network=_grant_agent_permission" in MAIN
    assert "from veio_extensions_center import open_extensions_dialog" in apps
    assert "skills_store = open_extensions_dialog(" in apps
    assert "settings_manage_tabs.addTab(settings_manage_integrations_page, 'التكاملات وMCP')" in MAIN
    assert "if not embedded and 'settings_manage_integrations_page' in globals():" in MAIN
    assert "settings_manage_plugins_page = open_extensions_dialog(" not in MAIN


def test_embedded_plugins_manager_is_responsive_and_survives_missing_runtime():
    assert "if manager is None:" in EXTENSIONS
    assert "if embedded:" in EXTENSIONS
    assert 'unavailable.setObjectName("veioExtensionsUnavailable")' in EXTENSIONS
    assert "dialog.setMinimumSize(0, 0)" in EXTENSIONS
    assert "QDialog#veioExtensionsCenter, QWidget#veioExtensionsCenter" in EXTENSIONS
    assert "if not embedded:\n        close_button = QPushButton(\"إغلاق\")" in EXTENSIONS


def test_deepseek_account_check_is_exposed_in_settings_and_bound():
    assert "settings_deepseek_probe_button = QPushButton('فحص حساب DeepSeek')" in MAIN
    assert "settings_deepseek_probe_button.clicked.connect(settings_deepseek_probe_clicked)" in MAIN
    assert "settings_deepseek_probe_button=settings_deepseek_probe_button" in MAIN
    assert "settings_deepseek_probe_status=settings_deepseek_probe_status" in MAIN
    assert "settings_deepseek_probe_status.setTextFormat(Qt.TextFormat.PlainText)" in MAIN


def test_deepseek_account_check_runs_off_the_ui_thread_and_redacts_errors():
    assert "from modules.core.providers.model_capabilities import probe_deepseek_account" in SETTINGS_SLOTS
    assert "class _DeepSeekProbeWorker(QRunnable):" in SETTINGS_SLOTS
    assert "QThreadPool.globalInstance().start(worker)" in SETTINGS_SLOTS
    assert "scrub_text(str(exc))" in SETTINGS_SLOTS
    assert "def settings_deepseek_probe_clicked():" in SETTINGS_SLOTS
    assert "capabilities_for(\"deepseek\", model_id)" in SETTINGS_SLOTS
    assert "موثق من المزود؛ غير مختبر حيًا" in SETTINGS_SLOTS
    assert "محول VEIO منفّذ" in SETTINGS_SLOTS
