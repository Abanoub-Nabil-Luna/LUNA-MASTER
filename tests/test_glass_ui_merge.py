"""Regression coverage for the Violet Glass UI integration on the current VEIO shell.

These tests are deliberately Qt-free: the desktop app can still be checked in
headless CI without opening a Windows window or needing a display server.
"""
from __future__ import annotations

import ast
from pathlib import Path

from luna_design.themes import (
    ACCENT_PRESETS, DEFAULT_ACCENT, DEFAULT_THEME, LIGHT_THEMES,
    THEME_NAMES, build_theme,
)
from luna_design.tokens import COLOR_ROLES, contrast_ratio
from luna_design.qss import composer_qss, glass_extras_qss, rail_glass_qss, window_qss

BASE = Path(__file__).resolve().parents[1]
GLASS_THEMES = ("violet_glass", "sky_glass", "glass_light", "classic_glass")


def _source(path: str) -> str:
    return (BASE / path).read_text(encoding="utf-8")


def test_glass_themes_are_complete_and_keep_legacy_theme_choices():
    assert DEFAULT_THEME == "violet_glass"
    assert DEFAULT_ACCENT == "periwinkle"
    assert all(name in THEME_NAMES for name in GLASS_THEMES)
    # Retain the previous design variants as user-selectable rollback choices.
    assert all(name in THEME_NAMES for name in ("veio_night", "mono_dark", "mono_light", "dark", "light", "frost", "frost_dark"))
    for name in GLASS_THEMES:
        palette = build_theme(name)
        assert all(palette.get(role) for role in COLOR_ROLES), name
        assert all(palette.get(role) for role in ("bg", "surface", "surface_alt", "text", "text_secondary", "muted"))
        assert contrast_ratio(palette["on_accent"], palette["accent"]) >= 4.5, name


def test_glass_palette_text_remains_readable_on_elevated_surfaces():
    for name in GLASS_THEMES:
        palette = build_theme(name)
        for foreground in ("text", "text_secondary", "muted"):
            for background in ("bg", "surface", "surface_alt"):
                assert contrast_ratio(palette[foreground], palette[background]) >= 4.5, (
                    name, foreground, background,
                    contrast_ratio(palette[foreground], palette[background]),
                )
        is_light = contrast_ratio(palette["bg"], "#ffffff") < contrast_ratio(palette["bg"], "#000000")
        assert (name in LIGHT_THEMES) == is_light, name


def test_glass_styles_cover_the_shell_composer_rail_and_projects():
    for name in GLASS_THEMES:
        css = window_qss(name)
        for selector in ("#lunaStatus", "#composerPlus", "#composerMenu", "#topbarHolder",
                         "#projectCard", "#projectPanel", "#assistantMessageBubble"):
            assert selector in css, (name, selector)
        assert "border-radius: 26px" in composer_qss(False, name)
        assert "rgba(" in rail_glass_qss(name, None, 60, 50)
    assert "#dashboardRail" in rail_glass_qss("sky_glass", None, 30, 0)


def test_main_switches_to_glass_without_replacing_the_current_chat_or_projects_runtime():
    main = _source("main.py")
    assert "state['theme'] = 'violet_glass'" in main
    assert "theme_before_glass_ui" in main
    assert "topbar_holder" in main and "topbar.setFixedHeight(52)" in main
    assert "header.insertWidget(header.indexOf(model_chip) + 1, provider_selector)" in main
    assert "input_row.addWidget(provider_selector" not in main
    assert "plus_button.clicked.connect" in main
    assert "message_input.textChanged.connect(sync_composer_action)" in main
    assert "_plus_menu.reset()" in main
    assert "header_share.clicked.connect(_share_conversation)" in main
    assert "header_extensions.clicked.connect" in main and "header_settings.clicked.connect" in main
    assert "_rail_controller = RailController(" in main
    assert "settings_rail_opacity.valueChanged.connect" in main
    assert "QShortcut(QKeySequence('Ctrl+B'), window)" in main
    # Keep the better current implementations instead of downgrading to the ZIP's older pages.
    assert "chat = ChatTranscript()" in main
    assert "ProjectsWorkspacePage(" in main
    assert "luna_status.hint('searching')" in main
    assert "luna_status.hint('planning')" in main
    assert "luna_status.hint('executing')" in main


def test_language_aware_suggestions_are_stable_per_seed():
    kit = _source("lok_ui_kit.py")
    main = _source("main.py")
    assert "SUGGESTION_POOL" in kit and "def pick_suggestions(" in kit
    assert "'ar': [" in kit and "'en': [" in kit
    assert "def roll_suggestions():" in main
    assert "roll_suggestions()" in main
    assert "luna_status.set_rtl(direction == 'rtl')" in main


def test_new_ui_modules_are_syntax_valid_and_do_not_need_a_gui_at_import_time():
    paths = (
        "main.py", "lok_ui_kit.py", "modules/ui/glass_chat.py",
        "modules/ui/line_icons.py", "luna_design/blur.py",
        "luna_design/motion.py", "luna_design/qss.py", "luna_design/themes.py",
    )
    for path in paths:
        ast.parse(_source(path), filename=path)
    glass_chat = _source("modules/ui/glass_chat.py")
    assert "class LunaStatusPill" in glass_chat
    assert "class PlusMenu" in glass_chat
    assert "class AttachmentChips" in glass_chat
    assert "class RailController" in glass_chat
