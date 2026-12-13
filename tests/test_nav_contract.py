# -*- coding: utf-8 -*-
"""حراسة التنقل — التنقل المركزي في الـHeader، هامش المصادر، وتبديل RTL/EN (محايد الهوية)."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAIN = (BASE / "main.py").read_text(encoding="utf-8")
QSS = (BASE / "luna_design/qss.py").read_text(encoding="utf-8")

NAV_MODES = ('nav_chat_button', 'nav_agent_button', 'nav_memory_button',
             'nav_study_button', 'nav_voice_button', 'nav_files_button',
             'nav_settings_button')


def test_header_has_central_nav_with_seven_modes():
    assert "header_nav = QWidget(); header_nav.setObjectName('headerNav')" in MAIN
    for name in NAV_MODES:
        assert f"{name} = make_header_nav_button(" in MAIN, name


def test_header_nav_targets_real_pages_without_deleting_the_rail():
    # الاتفاقية الموحدة: الشات والوكلاء والذاكرة والدراسة صفحات، والصوت من Settings.
    for name in ('nav_chat_button', 'nav_agent_button', 'nav_memory_button',
                 'nav_study_button'):
        assert f"{name}.clicked.connect(lambda: pages.setCurrentWidget(" in MAIN, name
    assert "nav_voice_button.clicked.connect(lambda: open_settings_section('audio'))" in MAIN
    assert "nav_files_button.clicked.connect(lambda: pages.setCurrentWidget(chat_page))" in MAIN
    assert "dashboard_rail = QFrame(); dashboard_rail.setObjectName('dashboardRail')" in MAIN
    assert "settings_nav_button.clicked.connect(lambda: pages.setCurrentWidget(settings_page)" in MAIN


def test_overflow_menu_keeps_extra_pages_reachable():
    assert "nav_more_button = QPushButton('المزيد')" in MAIN
    assert "nav_more_menu.addAction('الرئيسية'" in MAIN
    assert "nav_more_menu.addAction('مركز التطوير الذاتي'" in MAIN


def test_header_nav_state_syncs_with_the_active_page():
    assert "('nav_chat_button', 'chat_page'), ('nav_agent_button', 'agent_page')" in MAIN
    assert "pages.currentChanged.connect(sync_dashboard_navigation)" in MAIN


def test_header_is_persistent_on_every_page():
    assert "topbar.setVisible(current is not dashboard_page)" not in MAIN


def test_sources_margin_is_288px_and_only_on_wide_windows():
    assert "sources_panel.setObjectName('sourcesPanel'); sources_panel.setFixedWidth(288)" in MAIN
    assert "window.width() < 1280" in MAIN


def test_sources_are_real_urls_only():
    sources_src = (Path(__file__).resolve().parents[1] / "modules" / "services" / "chat_runtime.py").read_text(encoding="utf-8")
    assert "_SOURCES_MARKER = '🌐 مصادر من الإنترنت:'" in sources_src
    assert "_SOURCES_URL_RE = re.compile(" in sources_src


def test_sources_panel_refreshes_on_new_messages_and_sessions():
    assert "def refresh_sources_panel(reset_hidden=False):" in MAIN
    assert "    refresh_sources_panel()" in MAIN
    assert "refresh_sources_panel(reset_hidden=True)" in MAIN


def test_sources_panel_is_closable_and_resize_aware():
    assert "sources_hide_button.clicked.connect(_toggle_sources_panel)" in MAIN
    assert "window.installEventFilter(_SourcesVisibilityFilter(window))" in MAIN


def test_rtl_en_toggle_is_persistent():
    assert "lang_toggle = QPushButton('EN'); lang_toggle.setObjectName('langToggle')" in MAIN
    assert "PARTIAL_FEATURES.state['layout_direction']" in MAIN
    assert "apply_layout_direction(_active_layout_direction())" in MAIN


def test_new_components_are_styled_from_tokens_only():
    for selector in ("QPushButton#headerNavLink", "QPushButton#langToggle",
                     "QFrame#sourcesPanel", "QLabel#sourcesBody"):
        assert selector in QSS, selector
