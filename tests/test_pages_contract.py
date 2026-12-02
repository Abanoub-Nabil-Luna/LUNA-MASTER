# -*- coding: utf-8 -*-
"""حراسة الصفحات — لوحة محتوى محدودة العرض، عروض 672/768، وبادجات الحالة الدلالية."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAIN = (BASE / "main.py").read_text(encoding="utf-8")
QSS = (BASE / "luna_design/qss.py").read_text(encoding="utf-8")


def test_plain_build_page_has_capped_canvas():
    assert "def _plain_build_page(title_text, subtitle_text='', object_name='', max_width=768):" in MAIN
    assert "canvas = QWidget(); canvas.setObjectName('pageCanvas'); canvas.setMaximumWidth(max_width)" in MAIN


def test_target_widths_match_content_types():
    assert "max_width=672" in MAIN
    for page in ("'الصوت'", "'الذاكرة'", "'الرؤية'", "'الوكيل'", "'الدراسة'", "'الملفات'", "'الإعدادات'"):
        assert page in MAIN, page


def test_semantic_badge_component_exists():
    assert "def _state_badge(text, tone='neutral', tooltip=''):." not in MAIN
    assert "def _state_badge(text, tone='neutral', tooltip=''):" in MAIN
    assert "badge.setObjectName('stateBadge'); badge.setProperty('tone', tone)" in MAIN


def test_agents_page_badge_reflects_real_provider_state():
    assert "agent_state_badge = _state_badge('READY', 'success'" in MAIN
    assert "ready = MODEL_ROUTER.is_ready('chat')" in MAIN
    assert "'READY' if ready else 'SETUP NEEDED'" in MAIN
    assert "pages.currentChanged.connect(sync_agent_state_badge)" in MAIN


def test_badge_styles_use_theme_tokens_only():
    assert "QLabel#stateBadge {" in QSS
    for tone in ('success', 'warn', 'danger'):
        assert f'QLabel#stateBadge[tone="{tone}"]' in QSS, tone
    for token in ("{t['success_dim']}", "{t['warn_dim']}", "{t['danger_dim']}"):
        assert token in QSS, token
