# -*- coding: utf-8 -*-
"""اختبارات طبقة بروتوكول Android — نظام #6.

تغطي: التوافق السلكي مع LinkSecurity.verify_request على الخادم (الطلب
المبني هنا يُقبل عند الخادم الحقيقي)، تزايد التسلسل ووحدته، التدوير مع مهلة
المفتاح السابق، التحقق الكامل للردود الموقَّعة، ورفض الإعادة/التلاعب/الناقص.
كل شيء حتمي بلا شبكة ولا ساعات حقيقية.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _candidate in (
    str(ROOT),
    str(ROOT / "modules"),
    str(ROOT / "modules" / "core"),
    str(ROOT / "modules" / "core" / "integrations"),
):
    if _candidate not in sys.path:
        sys.path.insert(0, _candidate)

from modules.core.integrations.loky_link_security import (  # noqa: E402
    LinkSecurity,
    SIGN_HEADER,
    SIGN_KEY_HEADER,
    SIGN_NONCE_HEADER,
    SIGN_SEQ_HEADER,
    SIGN_TS_HEADER,
)
from modules.core.integrations.veio_android_protocol import (  # noqa: E402
    AndroidProtocolError,
    AndroidProtocolSession,
    ProtocolClientConfig,
    SequenceTracker,
    build_server_response,
)

FIXED_NOW = 1_700_000_000.0
DEVICE_ID = "pixel-1"
KEY_ID = "k1"
KEY = "unit-test-signing-key"
SERVER_KEY_ID = "srv-k1"
SERVER_KEY = "unit-test-response-key"


def _counter(prefix: str):
    state = {"n": 0}

    def factory() -> str:
        state["n"] += 1
        return prefix + str(state["n"]).zfill(4)

    return factory


def _config(nonce_prefix: str = "n-") -> ProtocolClientConfig:
    return ProtocolClientConfig(
        device_id=DEVICE_ID,
        clock=lambda: FIXED_NOW,
        nonce_factory=_counter(nonce_prefix),
    )


def _session(**overrides) -> AndroidProtocolSession:
    params = {
        "device_id": DEVICE_ID,
        "key_id": KEY_ID,
        "key": KEY,
        "response_key": SERVER_KEY,
        "response_key_id": SERVER_KEY_ID,
        "config": _config(),
    }
    params.update(overrides)
    return AndroidProtocolSession(**params)


def _server_device() -> dict:
    return {"id": DEVICE_ID, "signing_key": KEY, "signing_key_id": KEY_ID}


# --------------------------- بناء الطلبات والتسلسل ---------------------------

def test_build_request_produces_all_five_signed_headers():
    session = _session()
    request = session.build_request(method="post", path="/v1/memory", body=b'{"fact":"x"}')
    assert request.method == "POST"
    assert set(request.headers) == {
        SIGN_KEY_HEADER, SIGN_TS_HEADER, SIGN_NONCE_HEADER,
        SIGN_SEQ_HEADER, SIGN_HEADER,
    }
    assert request.headers[SIGN_KEY_HEADER] == KEY_ID
    assert request.meta["nonce"] == "n-0001"
    assert request.meta["sequence"] == 1


def test_sequence_increments_and_nonces_stay_unique():
    session = _session()
    first = session.build_request(method="GET", path="/v1/status")
    second = session.build_request(method="GET", path="/v1/status")
    assert second.meta["sequence"] == first.meta["sequence"] + 1
    assert second.meta["nonce"] != first.meta["nonce"]


def test_sequence_store_persists_across_sessions():
    store: dict = {}
    first = _session(sequence_store=store)
    first.build_request(method="GET", path="/v1/status")
    second = _session(sequence_store=store)
    request = second.build_request(method="GET", path="/v1/status")
    assert request.meta["sequence"] == 2


def test_signer_rejects_bad_path_and_oversized_body():
    session = _session()
    with pytest.raises(AndroidProtocolError):
        session.build_request(method="GET", path="v1/status")
    with pytest.raises(AndroidProtocolError):
        session.build_request(method="GET", path="/v1/status", body=b"x" * (256 * 1024 + 1))


def test_config_rejects_empty_device_and_bad_window():
    with pytest.raises(AndroidProtocolError):
        ProtocolClientConfig(device_id="  ")
    with pytest.raises(AndroidProtocolError):
        ProtocolClientConfig(device_id="d", timestamp_window=-1)


# --------------------- التوافق السلكي مع جهة الخادم الحقيقية ---------------------

def test_built_request_passes_real_server_side_verification():
    session = _session()
    request = session.build_request(method="POST", path="/v1/memory", body=b'{"fact":"x"}')
    security = LinkSecurity()
    ok, reason = security.verify_request(
        _server_device(),
        method=request.method,
        path=request.path,
        headers=dict(request.headers),
        body=request.body,
        now=FIXED_NOW,
    )
    assert ok is True and reason is None


def test_replayed_request_is_rejected_by_server_side_guard():
    session = _session()
    request = session.build_request(method="POST", path="/v1/memory", body=b'{"fact":"x"}')
    security = LinkSecurity()
    device = _server_device()
    ok, _ = security.verify_request(
        device, method=request.method, path=request.path,
        headers=dict(request.headers), body=request.body, now=FIXED_NOW,
    )
    assert ok is True
    ok2, reason2 = security.verify_request(
        device, method=request.method, path=request.path,
        headers=dict(request.headers), body=request.body, now=FIXED_NOW,
    )
    assert ok2 is False and "إعادة" in str(reason2)


def test_rotated_key_signs_immediately_and_server_accepts_in_grace():
    session = _session()
    session.rotate_signing_key(new_key_id="k2", new_key="brand-new-key")
    request = session.build_request(method="GET", path="/v1/status")
    assert request.headers[SIGN_KEY_HEADER] == "k2"
    device = {
        "id": DEVICE_ID,
        "signing_key": "brand-new-key",
        "signing_key_id": "k2",
        "signing_prev_key_id": KEY_ID,
        "signing_prev_key": KEY,
        "signing_prev_until": FIXED_NOW + 600.0,
    }
    ok, reason = LinkSecurity().verify_request(
        device, method=request.method, path=request.path,
        headers=dict(request.headers), body=request.body, now=FIXED_NOW,
    )
    assert ok is True and reason is None


def test_rotate_key_rejects_empty_values():
    session = _session()
    with pytest.raises(AndroidProtocolError):
        session.rotate_signing_key(new_key_id="", new_key="x")
    with pytest.raises(AndroidProtocolError):
        session.rotate_signing_key(new_key_id="k2", new_key=" ")


# ------------------------------ ردود الخادم الموقَّعة ------------------------------

def _signed_response(session: AndroidProtocolSession, request, *, body: bytes = b"ok",
                     sequence: int = 1, nonce: str = "resp-0001", now: float = FIXED_NOW) -> dict:
    return build_server_response(
        key=SERVER_KEY,
        key_id=SERVER_KEY_ID,
        method=request.method,
        path=request.path,
        request_nonce=request.meta["nonce"],
        body=body,
        sequence=sequence,
        nonce=nonce,
        now=now,
    )


def test_signed_response_roundtrip_is_accepted():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    response = _signed_response(session, request)
    verdict = session.verify_response(response, request=request, body=b"ok")
    assert verdict.ok is True and verdict.reason_ar == ""


def test_response_replay_is_rejected():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    response = _signed_response(session, request)
    assert session.verify_response(response, request=request, body=b"ok").ok is True
    replay = session.verify_response(response, request=request, body=b"ok")
    assert replay.ok is False and "إعادة إرسال" in replay.reason_ar


def test_tampered_response_body_is_rejected():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    response = _signed_response(session, request, body=b"ok")
    verdict = session.verify_response(response, request=request, body=b"evil")
    assert verdict.ok is False and "توقيع الرد غير صالح" in verdict.reason_ar


def test_response_bound_to_different_request_nonce_is_rejected():
    session = _session()
    first = session.build_request(method="GET", path="/v1/status")
    second = session.build_request(method="GET", path="/v1/status")
    response = _signed_response(session, second)
    verdict = session.verify_response(response, request=first, body=b"ok")
    assert verdict.ok is False and "لا يطابق الطلب الأصلي" in verdict.reason_ar


def test_stale_response_is_rejected():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    response = _signed_response(session, request, now=FIXED_NOW - 400.0)
    verdict = session.verify_response(response, request=request, body=b"ok")
    assert verdict.ok is False and "النافذة الزمنية" in verdict.reason_ar


def test_response_missing_fields_is_rejected():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    verdict = session.verify_response({}, request=request, body=b"ok")
    assert verdict.ok is False and "ناقص الحقول" in verdict.reason_ar
    verdict2 = session.verify_response("not-a-dict", request=request, body=b"ok")
    assert verdict2.ok is False and "كائن بيانات" in verdict2.reason_ar


def test_response_sequence_regression_is_rejected_after_signature():
    session = _session()
    request = session.build_request(method="GET", path="/v1/status")
    first = _signed_response(session, request, sequence=5, nonce="resp-a")
    assert session.verify_response(first, request=request, body=b"ok").ok is True
    older = _signed_response(session, request, sequence=4, nonce="resp-b")
    verdict = session.verify_response(older, request=request, body=b"ok")
    assert verdict.ok is False and "مكرر أو رجوعي" in verdict.reason_ar


def test_server_response_builder_rejects_oversized_body():
    with pytest.raises(AndroidProtocolError):
        build_server_response(
            key=SERVER_KEY, key_id=SERVER_KEY_ID, method="GET", path="/v1/status",
            request_nonce="n", body=b"x" * (256 * 1024 + 1),
        )


# ------------------------------- إعادة المزامنة -------------------------------

def test_resync_never_moves_backwards():
    tracker = SequenceTracker()
    assert tracker.next() == 1
    tracker.resync(10)
    assert tracker.next() == 11
    tracker.resync(2)
    assert tracker.next() == 12
    assert tracker.last == 12


def test_resync_rejects_non_numeric_values():
    tracker = SequenceTracker()
    with pytest.raises(AndroidProtocolError):
        tracker.resync("not-a-number")


def test_session_resync_uses_tracker():
    session = _session()
    session.resync_sequence(7)
    request = session.build_request(method="GET", path="/v1/status")
    assert request.meta["sequence"] == 8
