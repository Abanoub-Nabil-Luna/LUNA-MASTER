# -*- coding: utf-8 -*-
"""حرس Stitch دفعة 3 — ترويسات الصفحات التحريرية، عروض المحتوى، والبادجات الدلالية."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MAIN = (BASE / "main.py").read_text(encoding="utf-8")
QSS = (BASE / "luna_design/qss.py").read_text(encoding="utf-8")


def test_plain_build_page_supports_eyebrow_and_capped_canvas():
    assert "def _plain_build_page(title_text, subtitle_text='', object_name='', eyebrow_text='', max_width=768):" in MAIN
    assert "canvas = QWidget(); canvas.setObjectName('pageCanvas'); canvas.setMaximumWidth(max_width)" in MAIN
    assert "canvas_layout.addWidget(_plain_label(eyebrow_text, 'eyebrow'))" in MAIN


def test_every_workspace_page_has_a_stitch_eyebrow():
    for eyebrow in ("'VOICE'", "'MEMORY'", "'VISION'", "'AGENTS'", "'STUDY'", "'FILES'", "'SETTINGS'",
                    "'IMPROVEMENT CENTER'"):
        assert f"eyebrow_text={eyebrow}" in MAIN, eyebrow


def test_target_widths_match_stitch():
    assert "eyebrow_text='VOICE', max_width=672" in MAIN
    assert "eyebrow_text='SETTINGS', max_width=672" in MAIN
    assert "eyebrow_text='MEMORY'\n" in MAIN
    assert "eyebrow_text='AGENTS'\n" in MAIN


def test_semantic_badge_component_exists():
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
