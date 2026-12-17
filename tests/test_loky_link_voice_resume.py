# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لدفتر استئناف الصوت."""
import pytest

from modules.core.loky_link_voice_resume import VoiceResumeLedger


def test_save_and_resume():
    v = VoiceResumeLedger()
    assert v.save("v1", 30_000, 120_000) is True
    assert v.has_resume("v1") is True
    assert v.resume_at("v1") == 30_000


def test_tail_ignored():
    v = VoiceResumeLedger(tail_ignore_ms=2_000)
    v.save("v1", 1_500, 120_000)
    assert v.has_resume("v1") is False
    assert v.resume_at("v1") == 0


def test_finished_drops_and_returns_false():
    v = VoiceResumeLedger()
    v.save("v1", 119_000, 120_000)
    assert v.mark_finished("v1") is True
    assert v.save("v2", 120_000, 120_000) is False   # اكتمل
    assert v.count() == 0


def test_lru_eviction():
    v = VoiceResumeLedger(max_entries=2)
    v.save("a", 10_000, 60_000)
    v.save("b", 10_000, 60_000)
    v.save("a", 20_000, 60_000)
    v.save("c", 10_000, 60_000)
    assert v.has_resume("a") and v.has_resume("c")
    assert not v.has_resume("b")


def test_pending_and_clear():
    v = VoiceResumeLedger()
    v.save("a", 30_000, 60_000)
    v.save("b", 500, 60_000)      # داخل الذيل: لا استئناف
    assert v.pending_resumes() == ["a"]
    assert v.clear() == 2
    assert v.count() == 0


def test_validation():
    v = VoiceResumeLedger()
    with pytest.raises(ValueError):
        v.save(" ", 0, 100)
    with pytest.raises(ValueError):
        v.save("v", -1, 100)
    with pytest.raises(ValueError):
        v.save("v", 0, 0)
    with pytest.raises(ValueError):
        VoiceResumeLedger(max_entries=0)
    with pytest.raises(ValueError):
        VoiceResumeLedger(tail_ignore_ms=-1)
