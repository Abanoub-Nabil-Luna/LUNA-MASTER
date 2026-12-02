# -*- coding: utf-8 -*-
"""حرس تخطيط Stitch — Alabaster Editorial Atelier (Concept 2).

يثبّت مقاييس التصميم المعتمد في الكود الفعلي:
Header 48px، Sidebar 256px، محتوى المحادثة 672px، Composer pill،
وألوان Paper/TerraSoft الدقيقة من مرجع Stitch.
"""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAIN = (BASE / "main.py").read_text(encoding="utf-8")


def test_header_is_48px_with_atelier_brand():
    assert "topbar.setFixedHeight(48)" in MAIN
    assert "atelier_label = QLabel('ATELIER')" in MAIN


def test_sidebar_is_fixed_256px_and_collapsible():
    assert "sidebar.setFixedWidth(256)" in MAIN
    assert "sidebar.setVisible(not sidebar.isVisible())" in MAIN


def test_chat_column_caps_at_672px():
    assert "chat_column.setMaximumWidth(672)" in MAIN


def test_composer_uses_pill_radius():
    qss = (BASE / "luna_design/qss.py").read_text(encoding="utf-8")
    assert "RADIUS['pill']" in qss


def test_alabaster_uses_exact_stitch_paper_hexes():
    themes = (BASE / "luna_design/themes.py").read_text(encoding="utf-8")
    for token in ("'bg': '#f8f6f1'", "'surface': '#ffffff'", "'hover': '#e6e1d6'",
                  "'border': '#dfd9cc'", "'border_strong': '#cbc3b2'",
                  "'text': '#1c1917'", "'text_secondary': '#44403c'",
                  "'muted': '#57534e'",
                  "'success': '#2d6a4f'", "'warn': '#92400e'", "'danger': '#b91c1c'",
                  "'surface_alt': '#efece4'", "'selected': '#faeae4'"):
        assert token in themes, token


def test_card_title_size_exists():
    tokens = (BASE / "luna_design/tokens.py").read_text(encoding="utf-8")
    assert "'card-title': 18," in tokens
