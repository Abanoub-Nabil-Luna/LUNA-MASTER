# -*- coding: utf-8 -*-
"""حراسة تخطيط الواجهة — مقاييس محايدة الهوية: Header 52 عائم، Sidebar 256، محتوى 672، Composer pill."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAIN = (BASE / "main.py").read_text(encoding="utf-8")


def test_header_is_52px_floating():
    assert "topbar.setFixedHeight(52)" in MAIN


def test_sidebar_is_fixed_256px_and_collapsible():
    assert "sidebar.setFixedWidth(256)" in MAIN
    assert "sidebar.setVisible(not sidebar.isVisible())" in MAIN


def test_chat_column_caps_at_672px():
    assert "chat_column.setMaximumWidth(672)" in MAIN


def test_composer_uses_pill_radius():
    qss = (BASE / "luna_design/qss.py").read_text(encoding="utf-8")
    assert "RADIUS['pill']" in qss


def test_card_title_size_exists():
    tokens = (BASE / "luna_design/tokens.py").read_text(encoding="utf-8")
    assert "'card-title': 18," in tokens
