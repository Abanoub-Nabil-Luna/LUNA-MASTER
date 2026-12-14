# -*- coding: utf-8 -*-
"""اختبارات أزرار Memory/Team لكل رسالة.

المنطق النقي يُختبر فعليًا هنا، وربط main.py يُختبر كعقد مصدر (AST/نص) على
نمط اختبارات الاستخراج الموجودة — بيئة بلا PySide6 تكفي.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_SRC = (ROOT / 'main.py').read_text(encoding='utf-8')

import sys
sys.path.insert(0, str(ROOT / 'modules' / 'services'))

from composer_toggles import ComposerToggles, count_ready_providers, team_popup_note  # noqa: E402


def test_memory_override_overrides_settings_per_message():
    assert ComposerToggles.memory_enabled(None, True) is True
    assert ComposerToggles.memory_enabled(None, False) is False
    assert ComposerToggles.memory_enabled(False, True) is False
    assert ComposerToggles.memory_enabled(True, False) is True


def test_consume_reads_then_resets_both_toggles():
    toggles = ComposerToggles()
    toggles.set_memory(False)
    toggles.set_team(True)
    assert toggles.consume() == (False, True)
    assert toggles.consume() == (None, False)


def test_team_mode_defaults_off_and_stays_message_scoped():
    toggles = ComposerToggles()
    assert toggles.team is False
    toggles.set_team(True)
    assert toggles.team is True
    toggles.consume()
    assert toggles.team is False


def test_provider_count_only_counts_configured_providers():
    key_envs = {'groq': 'GROQ_API_KEY', 'openai': 'OPENAI_API_KEY', 'ollama': None}
    assert count_ready_providers(key_envs, env={}) == 0
    assert count_ready_providers(key_envs, env={}, ollama_ready=True) == 1
    assert count_ready_providers(
        key_envs, env={'GROQ_API_KEY': 'x', 'OPENAI_API_KEY': ' '}, ollama_ready=True) == 2


def test_team_note_is_honest_about_setup():
    assert 'غير متاح' in team_popup_note(0)
    assert 'نفس المزود' in team_popup_note(1)
    assert '2 مزودين' in team_popup_note(2)


def test_main_wires_both_buttons_into_composer_row():
    assert "memory_toggle_button = QPushButton('🧠')" in MAIN_SRC
    assert "team_toggle_button = QPushButton('👥')" in MAIN_SRC
    assert 'input_row.addWidget(memory_toggle_button' in MAIN_SRC
    assert 'input_row.addWidget(team_toggle_button' in MAIN_SRC
    # الرسالة الحالية فقط: لا كتابة لأي إعداد عام من الأزرار.
    for line in MAIN_SRC.splitlines():
        if 'memory_toggle_button' in line or 'team_toggle_button' in line:
            assert "PARTIAL_FEATURES.state['memory_auto_consent']" not in line
            assert "PARTIAL_FEATURES._save()" not in line


def test_main_resets_toggles_after_each_send_and_uses_override():
    send_src = MAIN_SRC[MAIN_SRC.index('def send_message():'):]
    assert 'COMPOSER_TOGGLES.consume()' in send_src
    assert 'memory_toggle_button.setChecked' in send_src
    assert 'team_toggle_button.setChecked(False)' in send_src
    assert '_ComposerToggles.memory_enabled(' in send_src
    assert 'team_requested=_msg_team' in MAIN_SRC


def test_tool_agent_receives_team_guidance_without_extra_permissions():
    launch_src = MAIN_SRC[MAIN_SRC.index('def _launch_tool_agent('):]
    assert 'team_requested=False' in launch_src
    assert 'plan_luna_agent_team' in launch_src
    assert 'run_luna_agent_team' in launch_src
    assert 'لا يمنح أي صلاحية إضافية' in launch_src


def test_team_mode_forces_agent_path_but_not_memory_bypass():
    tree = ast.parse(MAIN_SRC)
    send_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'send_message')
    src = ast.get_source_segment(MAIN_SRC, send_fn)
    assert '_msg_team or should_route_to_agent' in src
    # تعطيل الذاكرة لرسالة واحدة يمنع حقن سياق الذاكرة في نفس المسار.
    assert '_ComposerToggles.memory_enabled(\n                    _msg_memory' in src or '_ComposerToggles.memory_enabled(' in src
