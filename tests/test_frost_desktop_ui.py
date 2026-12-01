from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
# The style-sheet templates moved into the luna_design package; message HTML stays in lok_ui_kit.
UI = (ROOT / 'modules' / 'ui' / 'lok_ui_kit.py').read_text(encoding='utf-8') + '\n' + (
    ROOT / 'modules' / 'ui' / 'luna_design' / 'qss.py').read_text(encoding='utf-8')


def test_home_has_custom_luna_listening_orb_not_a_text_placeholder():
    assert 'class FrostOrbButton(QPushButton):' in MAIN
    assert 'hero_orb_button = FrostOrbButton()' in MAIN
    assert 'QPainter' in MAIN and 'QRadialGradient' in MAIN


def test_home_hides_legacy_monitor_strip_and_uses_full_canvas():
    assert 'monitor.setVisible(current is not dashboard_page)' in MAIN
    assert 'dashboard_content = QFrame(); dashboard_content.setObjectName(\'dashboardCanvas\')' in MAIN


def test_home_has_real_status_cards_and_theme_selection_menu():
    assert 'privacy_card = QFrame(); privacy_card.setObjectName(\'frostCard\')' in MAIN
    assert 'context_card = QFrame(); context_card.setObjectName(\'frostCard\')' in MAIN
    assert 'suggestions_card = QFrame(); suggestions_card.setObjectName(\'frostCard\')' in MAIN
    assert 'theme_menu = hamburger_menu.addMenu(\'المظهر والألوان\')' in MAIN
    assert 'def apply_luna_theme(theme_name):' in MAIN


def test_light_theme_content_does_not_force_white_headings_or_dark_code_text():
    assert "color:{PALETTE['text']}" in UI
    assert "color:#ffffff" not in UI.lower()
    assert "color:#e6e6e6" not in UI.lower()


def test_dashboard_does_not_retain_old_dark_card_colors():
    assert "rgba(16,40,58,0.92)" not in MAIN
    assert "#1D465A" not in MAIN
    assert "#91B0BF" not in MAIN


def test_theme_menu_marks_the_active_appearance_and_syncs_when_changed():
    assert '_theme_action.setCheckable(True)' in MAIN
    assert 'def sync_theme_action_states(theme_name=None):' in MAIN
    assert 'sync_theme_action_states(theme_name)' in MAIN


def test_improvement_centre_has_an_active_rail_destination():
    assert 'learning_nav_button: current is improvement_page' in MAIN


def test_dashboard_connection_badge_reports_configuration_not_fake_online_state():
    assert 'def sync_dashboard_api_status():' in MAIN
    assert 'API CONFIGURED' in MAIN and 'SETUP NEEDED' in MAIN
    assert "MODEL_ROUTER.is_ready('chat')" in MAIN
    assert 'configuration, not a network ping' in MAIN
    assert 'dashboardOnline[configured="true"]' in UI
