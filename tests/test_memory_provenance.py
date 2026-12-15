# -*- coding: utf-8 -*-
"""اختبارات إسناد المصدر في الذاكرة الدلالية وعقد الربط في main.py."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_memory_plus import SemanticMemory  # noqa: E402


def test_add_records_origin_session(tmp_path):
    memory = SemanticMemory(tmp_path / "memory")
    result = memory.add("المستخدم يفضل اللوتس بدل الأوفيس", source="user",
                        origin="sess_abc12345")
    assert result["action"] == "added"
    assert result["item"]["origin"] == "sess_abc12345"


def test_context_block_shows_provenance(tmp_path):
    memory = SemanticMemory(tmp_path / "memory")
    memory.add("قرار ترحيل قاعدة البيانات لـPostgres", source="user",
               origin="sess_origin99")
    block = memory.context_block("ترحيل قاعدة البيانات", limit=3)
    assert "من محادثة sess_origin" in block
    assert block.startswith("[ذاكرة LUNA")


def test_origin_is_sanitized(tmp_path):
    memory = SemanticMemory(tmp_path / "memory")
    result = memory.add("معلومة بسيطة", origin="../hack;drop")
    assert result["item"]["origin"] == "hackdrop"


def test_secret_rejection_still_wins(tmp_path):
    memory = SemanticMemory(tmp_path / "memory")
    result = memory.add("المفتاح بتاعي sk-abcdefgh12", origin="sess_ok123")
    assert result["action"] == "rejected"


def test_main_routes_save_memory_through_plus_store():
    pytest.importorskip("main_source")
    from main_source import main_source
    main = main_source()
    assert "MEMORY_PLUS.add(fact, source='user', origin=_origin)" in main
    assert "لم أحفظ المعلومة" in main
    assert "حُدّثت معلومة أقدم" in main
