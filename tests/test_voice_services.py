# -*- coding: utf-8 -*-
"""اختبارات مدير خدمات الصوت — دورة حياة حقيقية بعمليات فعلية (بلا شبكة ولا حزم خارجية).

الفحوص الحاكمة:
- دورة حياة كاملة: start → running بـPID حي → status → stop → العملية تنتهي فعلًا.
- صدق الحالة: غير مجهزة = not_configured مع كيفية الإعداد (لا ادعاء تشغيل).
- الأمان: المدير لا يلمس سوى العمليات التي بدأها؛ خدمة غير معروفة تُرفض.
- أوامر المحادثة: مطابقة «شغّل livekit» / «أوقف كل خدمات الصوت» بدقة وبلا التقاط زائد.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / 'modules' / 'core'
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_voice_services import (  # noqa: E402
    KNOWN_SERVICES,
    VoiceServiceError,
    VoiceServiceManager,
    match_voice_start_command,
    match_voice_stop_command,
)

# عملية حقيقية قصيرة الحياة للتشغيل والإيقاف — نفس بايثون البيئة، بلا شبكة.
SLEEP_CMD = [sys.executable, '-c', 'import time; time.sleep(30)']


@pytest.fixture()
def mgr(monkeypatch):
    monkeypatch.delenv('LOKY_VOICE_GATEWAY_CMD', raising=False)
    monkeypatch.delenv('LOKY_VOICE_LIVEKIT_CMD', raising=False)
    monkeypatch.delenv('LOKY_VOICE_PIPECAT_CMD', raising=False)
    monkeypatch.delenv('LOKY_PIPECAT_CLIENT_URL', raising=False)
    events = []
    m = VoiceServiceManager(audit=lambda e, d: events.append((e, d)))
    m.test_events = events
    yield m
    m.stop_all()


# ---------------------------------------------------------------- الحالة الصادقة
def test_status_honest_when_nothing_configured(mgr):
    st = mgr.status()
    for name in KNOWN_SERVICES:
        assert st[name]['state'] == 'not_configured'
        assert st[name]['pid'] is None
    assert st['pipecat_client_url'] is None


def test_start_unconfigured_returns_truthful_setup_guide(mgr):
    out = mgr.start('livekit')
    assert out['state'] == 'not_configured'
    assert 'LOKY_VOICE_LIVEKIT_CMD' in out['error']  # كيفية الإعداد موثقة في الرد
    assert mgr.test_events == []  # لا أحداث تشغيل وهمية


def test_status_marks_configured_when_env_set(monkeypatch, mgr):
    monkeypatch.setenv('LOKY_VOICE_GATEWAY_CMD', 'noop-server --dev')
    st = mgr.status()
    assert st['gateway']['state'] == 'configured'
    assert st['gateway']['env'] == 'LOKY_VOICE_GATEWAY_CMD'


# ---------------------------------------------------------------- دورة حياة حقيقية
def test_full_lifecycle_start_status_stop(mgr, monkeypatch):
    monkeypatch.setenv('LOKY_VOICE_GATEWAY_CMD', ' '.join(SLEEP_CMD))
    out = mgr.start('gateway')
    assert out['state'] == 'running'
    pid = out['pid']
    assert isinstance(pid, int)
    proc = mgr._procs['gateway']
    assert proc.poll() is None  # حية فعلًا

    st = mgr.status()
    assert st['gateway']['state'] == 'running'
    assert st['gateway']['pid'] == pid

    again = mgr.start('gateway')
    assert again['state'] == 'already_running'
    assert again['pid'] == pid

    stopped = mgr.stop('gateway')
    assert stopped['state'] == 'stopped'
    # العملية انتهت فعلاً (لمعدل 5 ثوانٍ)
    deadline = time.time() + 5
    while proc.poll() is None and time.time() < deadline:
        time.sleep(0.05)
    assert proc.poll() is not None

    st2 = mgr.status()
    assert st2['gateway']['state'] == 'configured'  # الأمر موجود، العملية انتهت
    assert any(e == 'voice_service_started' for e, _ in mgr.test_events)
    assert any(e == 'voice_service_stopped' for e, _ in mgr.test_events)


def test_stop_without_start_is_already_stopped(mgr):
    out = mgr.stop('pipecat')
    assert out['state'] == 'already_stopped'


def test_stop_all_stops_started_process(mgr, monkeypatch):
    monkeypatch.setenv('LOKY_VOICE_PIPECAT_CMD', ' '.join(SLEEP_CMD))
    assert mgr.start('pipecat')['state'] == 'running'
    proc = mgr._procs['pipecat']
    mgr.stop_all()
    deadline = time.time() + 5
    while proc.poll() is None and time.time() < deadline:
        time.sleep(0.05)
    assert proc.poll() is not None
    assert mgr.status()['pipecat']['state'] == 'configured'


def test_start_failed_is_reported_not_swallowed(mgr, monkeypatch):
    monkeypatch.setenv('LOKY_VOICE_LIVEKIT_CMD', 'definitely_not_a_real_binary_xyz')
    out = mgr.start('livekit')
    assert out['state'] == 'start_failed'
    assert out['error'].strip() != ''


def test_unknown_service_raises(mgr):
    with pytest.raises(VoiceServiceError, match='غير معروفة'):
        mgr.start('spotify')
    with pytest.raises(VoiceServiceError, match='غير معروفة'):
        mgr.stop('spotify')


def test_voice_services_status_text_is_valid_json(mgr):
    import json
    data = json.loads(mgr.voice_services_status_text())
    assert set(k for k in data if k != 'pipecat_client_url') == set(KNOWN_SERVICES)


def test_pipecat_client_url_from_env(monkeypatch, mgr):
    monkeypatch.setenv('LOKY_PIPECAT_CLIENT_URL', 'ws://127.0.0.1:8760')
    assert mgr.status()['pipecat_client_url'] == 'ws://127.0.0.1:8760'


# ---------------------------------------------------------------- أوامر المحادثة
@pytest.mark.parametrize('text,expected', [
    ('شغّل livekit', 'livekit'),
    ('شغل livekit: الغرفة الرئيسية', 'livekit'),
    ('ابدأ خدمة pipecat', 'pipecat'),
    ('ابدئي خادم gateway', 'gateway'),
    ('ابدأ خدمة pipecat مع الإعدادات الحالية', 'pipecat'),
])
def test_start_command_matches(text, expected):
    assert match_voice_start_command(text) == expected


@pytest.mark.parametrize('text,expected', [
    ('أوقف livekit', 'livekit'),
    ('اوقف خدمة pipecat', 'pipecat'),
    ('اقفل كل خدمات الصوت', 'all'),
    ('وقف خدمات الصوت', 'all'),
    ('اقفل gateway', 'gateway'),
])
def test_stop_command_matches(text, expected):
    assert match_voice_stop_command(text) == expected


@pytest.mark.parametrize('text', [
    'شغّل كروم',                      # مش خدمة صوت
    'شغّل لاعب الموسيقى',
    'اقفل التطبيق',
    'أوقف الوكيل',
    'ابدأ مذاكرة',
    '',
])
def test_commands_do_not_overcapture(text):
    assert match_voice_start_command(text) is None
    assert match_voice_stop_command(text) is None
