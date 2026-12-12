# -*- coding: utf-8 -*-
"""اختبارات كشف نهاية الدور: افتراضي مفتوح، ومسار smart يتطلب نموذجًا محليًا."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_turn_detection as T  # noqa: E402


def test_mode_off_by_default(monkeypatch):
    monkeypatch.delenv('LOKY_TURN_DETECTION', raising=False)
    assert T.mode() == 'off'
    # الوضع المغلق = السلوك الحالي دائمًا (إغلاق الجملة)
    assert T.should_close_utterance([0.01] * 10, end_frames=45) is True


def test_smart_without_model_falls_back_open(monkeypatch):
    monkeypatch.setenv('LOKY_TURN_DETECTION', 'smart')
    monkeypatch.delenv('LOKY_SMART_TURN_MODEL_PATH', raising=False)
    # جملة قصيرة سكوتها قصير مع كلام نشط → يفضل الاستمرار
    # كل فريم عيّنة صوتية RMS≈0.02 — أعلى من عتبة الهدوء 0.004
    assert T.should_close_utterance([[0.02] * 32] * 60, end_frames=45, silence_frames=20) is False
    # سكوت طويل (3 أضعاف الحد) → إغلاق مؤكد
    assert T.should_close_utterance([[0.02] * 32] * 60, end_frames=45, silence_frames=200) is True


def test_speech_segmenter_has_turn_hook():
    src = (ROOT / 'modules' / 'core' / "core_voice" / 'loky_speech.py').read_text(encoding='utf-8')
    assert 'LOKY_TURN_DETECTION' in src or 'should_close_utterance' in src
