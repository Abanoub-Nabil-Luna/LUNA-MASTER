# -*- coding: utf-8 -*-
"""اختبارات ضاغط سياق الحوار — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_context_compressor.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_context_compressor", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def msg(role="user", text="سلام عليكم"):
    return {"role": role, "text": text}


def test_budget_validation(mod):
    with pytest.raises(ValueError):
        mod.compress_context([], budget=10)
    with pytest.raises(ValueError):
        mod.compress_context([], recent_keep=-1)
    with pytest.raises(ValueError):
        mod.compress_context([], old_line_budget=5)


def test_small_conversation_kept_verbatim(mod):
    conversation = [msg("user", "سؤال أول"), msg("luna", "جواب أول"),
                    msg("user", "سؤال ثانٍ"), msg("luna", "جواب ثانٍ")]
    report = mod.compress_context(conversation, budget=2000, recent_keep=4)
    assert report.summarized_count == 0
    assert len(report.kept_ids) == 4
    assert "سؤال أول" in report.context_text


def test_old_messages_summarized_to_lines(mod):
    conversation = [msg("user", f"رسالة قديمة رقم {i} " + "نص" * 40) for i in range(5)]
    conversation += [msg("user", "رسالة حديثة")]
    report = mod.compress_context(conversation, budget=4000, recent_keep=1, old_line_budget=60)
    assert report.summarized_count == 5
    assert report.context_text.startswith("[سياق أقدم مضغوط]")
    assert "رسالة حديثة" in report.context_text
    assert len(report.context_text) < 4000


def test_budget_trims_from_oldest_first(mod):
    conversation = [msg("user", "قديم جدًا " * 50) for _ in range(3)]
    conversation += [msg("luna", "حديث مهم")]
    report = mod.compress_context(conversation, budget=300, recent_keep=1, old_line_budget=100)
    assert report.used_chars <= 300
    assert "حديث مهم" in report.context_text


def test_unknown_roles_counted_dropped(mod):
    conversation = [msg("bot", "دور مجهول"), msg("user", "سليم"), "خيط"]
    report = mod.compress_context(conversation, budget=1000)
    assert report.dropped_count == 2
    assert report.kept_ids == (1,)


def test_empty_input_returns_empty_report(mod):
    report = mod.compress_context([], budget=500)
    assert report.context_text == "" and report.kept_ids == ()
    assert report.dropped_count == 0


def test_clip_marks_truncation(mod):
    clipped = mod._clip("أ" * 300, 50)
    assert len(clipped) == 50
    assert clipped.endswith("…")


def test_clip_normalizes_whitespace(mod):
    assert mod._clip("نص   مبعثر\nعلى  أسطر", 100) == "نص مبعثر على أسطر"


def test_report_numbers_consistent(mod):
    conversation = [msg("user", "نص " * 30) for _ in range(4)]
    conversation.append(msg("luna", "أحدث رد"))
    report = mod.compress_context(conversation, budget=1500, recent_keep=2)
    assert report.summarized_count + len(report.kept_ids) + report.dropped_count >= 4
    assert report.used_chars <= report.budget


def test_recent_messages_never_lost_when_budget_allows(mod):
    conversation = [msg("user", "قديم"), msg("luna", "الأخير")]
    report = mod.compress_context(conversation, budget=1000, recent_keep=2)
    assert "الأخير" in report.context_text
    assert report.kept_ids == (0, 1)
