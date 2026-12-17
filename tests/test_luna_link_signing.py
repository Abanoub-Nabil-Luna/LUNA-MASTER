"""اختبارات توقيع الروابط ومكافحة الإعادة (النظام 6): قانون حتمي، انحراف زمني، تتابع، وذاكرة nonce."""

import hashlib

import pytest

from modules.core.integrations.luna_link_signing import (
    CANONICAL_VERSION,
    DEFAULT_MAX_SKEW_MS,
    ReplayGuard,
    SigningError,
    Verdict,
    canonical_request_bytes,
    compute_request_signature,
    new_session_key,
    sign_request,
    verify_body,
    verify_request,
)

_KEY = b"unit-test-session-key-" + b"k" * 10  # 32 بايت بالضبط


def _clock(start: int = 1_000_000):
    state = {"now": start}

    def now_ms():
        return state["now"]

    return state, now_ms


def _signed(**overrides):
    kwargs = dict(body=b'{"action":"ping"}', timestamp_ms=1_000_000, sequence=1)
    kwargs.update(overrides)
    body = kwargs.pop("body")
    return sign_request(_KEY, "POST", "/bridge/command", body, **kwargs), body


def _guard(**kwargs):
    state, now_fn = _clock()
    guard = ReplayGuard(now_ms_fn=now_fn, **kwargs)
    return state, guard


def test_canonical_bytes_are_exact_and_stable():
    canonical = canonical_request_bytes("POST", "/x", "a" * 64, 5, 2, "n1")
    assert canonical == f"{CANONICAL_VERSION}|POST|/x|{'a' * 64}|5|2|n1".encode("utf-8")


def test_sign_request_envelope_shape_and_signature():
    envelope, body = _signed()
    assert envelope["version"] == CANONICAL_VERSION
    assert envelope["body_sha256"] == hashlib.sha256(body).hexdigest()
    assert len(envelope["nonce"]) == 32  # token_hex(16)
    canonical = canonical_request_bytes(
        envelope["method"], envelope["path"], envelope["body_sha256"],
        envelope["timestamp_ms"], envelope["sequence"], envelope["nonce"],
    )
    assert envelope["signature"] == compute_request_signature(_KEY, canonical)


def test_roundtrip_verify_accepts_fresh_request():
    envelope, body = _signed()
    state, guard = _guard()
    verdict = verify_request(_KEY, envelope, guard, now_ms=1_000_000, body=body)
    assert verdict.allowed is True
    assert verdict.reasons == ("ok",)
    assert guard.last_sequence == 1
    assert guard.nonce_count == 1


def test_signature_tampering_is_denied_without_state_change():
    envelope, _ = _signed()
    state, guard = _guard()
    tampered = dict(envelope)
    tampered["signature"] = "0" * 64
    verdict = verify_request(_KEY, tampered, guard, now_ms=1_000_000)
    assert verdict.allowed is False
    assert verdict.reasons == ("signature_invalid",)
    # فشل التوقيع لا يحرّك حالة الحارس إطلاقًا.
    assert guard.last_sequence == 0 and guard.nonce_count == 0


def test_signature_covers_every_field_individually():
    """عبث أي حقل يدخل القانون يكسر التوقيع — تغطية حقل-بحقل."""
    mutations = [
        {"method": "PUT"},
        {"path": "/bridge/other"},
        {"timestamp_ms": 1_000_001},
        {"sequence": 2},
        {"nonce": "different-nonce-00000000000000000000000000000"},
    ]
    for mutation in mutations:
        envelope, _ = _signed(**mutation)
        # نعيد التوقيع للحصول على مغلف صحيح ثم نعبث الحقل بعد التوقيع.
        fresh, _ = _signed()
        fresh.update(mutation)
        state, guard = _guard()
        verdict = verify_request(_KEY, fresh, guard, now_ms=1_000_000)
        assert verdict.allowed is False, mutation
        assert verdict.reasons == ("signature_invalid",), mutation


def test_wrong_key_is_denied():
    envelope, _ = _signed()
    state, guard = _guard()
    verdict = verify_request(new_session_key(), envelope, guard, now_ms=1_000_000)
    assert verdict.reasons == ("signature_invalid",)


def test_body_mismatch_detected_when_raw_body_checked():
    envelope, _ = _signed()
    state, guard = _guard()
    verdict = verify_request(_KEY, envelope, guard, now_ms=1_000_000, body=b'{"action":"evil"}')
    assert verdict.reasons == ("body_mismatch",)


def test_verify_body_helpers():
    envelope, body = _signed()
    assert verify_body(envelope, body) is True
    assert verify_body(envelope, b"other") is False
    assert verify_body({"body_sha256": "zz"}, body) is False
    assert verify_body({}, body) is False


def test_skew_window_rejects_old_and_future():
    envelope, _ = _signed(timestamp_ms=1_000_000)
    state, guard = _guard()
    state["now"] = 1_000_000 + DEFAULT_MAX_SKEW_MS + 1
    verdict = verify_request(_KEY, envelope, guard)
    assert verdict.reasons == ("timestamp_too_old",)

    envelope2, _ = _signed(timestamp_ms=1_000_000)
    state2, guard2 = _guard()
    # طابع مستقبلي يتجاوز النافذة.
    verdict2 = verify_request(_KEY, envelope2, guard2, now_ms=1_000_000 - DEFAULT_MAX_SKEW_MS - 1)
    assert verdict2.reasons == ("timestamp_too_new",)


def test_skew_window_boundary_is_inclusive():
    envelope, _ = _signed(timestamp_ms=1_000_000)
    state, guard = _guard()
    state["now"] = 1_000_000 + DEFAULT_MAX_SKEW_MS  # بالضبط على الحد = مقبول
    verdict = verify_request(_KEY, envelope, guard)
    assert verdict.allowed is True


def test_sequence_replay_and_rollback_are_denied():
    state, guard = _guard()
    e1, _ = _signed(sequence=5)
    assert verify_request(_KEY, e1, guard, now_ms=1_000_000).allowed is True
    # إعادة نفس التسلسل.
    e1_again, _ = _signed(sequence=5, nonce="nonce-b-" + "x" * 25, timestamp_ms=1_000_001)
    assert verify_request(_KEY, e1_again, guard, now_ms=1_000_001).reasons == ("sequence_replayed",)
    # تراجع لرقم أقل.
    e0, _ = _signed(sequence=3, nonce="nonce-c-" + "x" * 25, timestamp_ms=1_000_002)
    assert verify_request(_KEY, e0, guard, now_ms=1_000_002).reasons == ("sequence_replayed",)
    # تسلسل أكبر يُقبل.
    e6, _ = _signed(sequence=6, nonce="nonce-d-" + "x" * 25, timestamp_ms=1_000_003)
    assert verify_request(_KEY, e6, guard, now_ms=1_000_003).allowed is True
    assert guard.last_sequence == 6


def test_nonce_replay_denied_even_with_higher_sequence():
    state, guard = _guard()
    e1, _ = _signed(sequence=1, nonce="same-nonce-" + "y" * 19)
    assert verify_request(_KEY, e1, guard, now_ms=1_000_000).allowed is True
    e2, _ = _signed(sequence=2, nonce="same-nonce-" + "y" * 19, timestamp_ms=1_000_001)
    verdict = verify_request(_KEY, e2, guard, now_ms=1_000_001)
    assert verdict.reasons == ("nonce_replayed",)
    # الرفض لا يثبّت التتابع: 2 يظل مقبولًا لاحقًا بـ nonce جديد.
    e2b, _ = _signed(sequence=2, nonce="fresh-nonce-" + "z" * 19, timestamp_ms=1_000_002)
    assert verify_request(_KEY, e2b, guard, now_ms=1_000_002).allowed is True


def test_rejected_request_does_not_pollute_state():
    """الطلب المرفوق وقت منتهٍ لا يستهلك الـ nonce ولا يرفع أرضية التتابع."""
    state, guard = _guard()
    envelope, _ = _signed(sequence=7, timestamp_ms=1_000_000)
    # الوقت تقدم كثيرًا: رفض زمني.
    state["now"] = 1_000_000 + DEFAULT_MAX_SKEW_MS + 5
    assert verify_request(_KEY, envelope, guard).allowed is False
    # نعيد الساعة للنافذة: نفس المغلف يُقبل لأن حالته لم تُثبّت.
    state["now"] = 1_000_000
    assert verify_request(_KEY, envelope, guard).allowed is True


def test_nonce_cache_evicts_oldest_lru():
    state, guard = _guard(nonce_cache_size=2)
    for index, nonce in enumerate(("n1", "n2", "n3"), start=1):
        envelope, _ = _signed(sequence=index, nonce=nonce, timestamp_ms=1_000_000 + index)
        assert verify_request(_KEY, envelope, guard, now_ms=1_000_000 + index).allowed is True
    assert guard.nonce_count == 2
    # n1 طُرد من الذاكرة (المحدودة عمدًا)، لكن إعادة مغلفه الأصلي بتسلسله
    # القديم تصطدم بأرضية التتابع الصارمة — دفاع متعمق حقيقي.
    original_n1, _ = _signed(sequence=1, nonce="n1", timestamp_ms=1_000_001)
    assert verify_request(_KEY, original_n1, guard, now_ms=1_000_010).reasons == ("sequence_replayed",)


def test_envelope_shape_failures():
    state, guard = _guard()
    base, _ = _signed()
    cases = [
        ({}, "envelope_missing_keys"),
        (dict(base, extra=1), "envelope_extra_keys"),
        ("not-a-dict", "envelope_not_object"),
        (dict(base, version="LNS0"), "version_unsupported"),
        (dict(base, method="post"), "method_invalid"),
        # انقلاب النوع: نص "5" يطابق قانون الرقم 5 فيمرّ التوقيع — يُرفض صراحةً.
        (dict(base, sequence="5"), "sequence_invalid"),
        (dict(base, timestamp_ms="1000000"), "timestamp_invalid"),
        (dict(base, path="no-slash"), "path_invalid"),
        (dict(base, body_sha256="XYZ"), "body_sha_invalid"),
        (dict(base, timestamp_ms=True), "timestamp_invalid"),
        (dict(base, sequence=0), "sequence_invalid"),
        (dict(base, nonce="bad nonce!"), "nonce_invalid"),
    ]
    for envelope, expected_reason in cases:
        verdict = verify_request(_KEY, envelope, guard, now_ms=1_000_000)
        assert verdict.allowed is False, expected_reason
        assert expected_reason in verdict.reasons, expected_reason


def test_sign_request_input_validation():
    with pytest.raises(SigningError) as short_key:
        sign_request(b"tiny", "POST", "/x")
    assert short_key.value.reason == "session_key_length_invalid"
    with pytest.raises(SigningError) as str_body:
        sign_request(_KEY, "POST", "/x", "text-not-bytes")
    assert str_body.value.reason == "body_not_bytes"
    with pytest.raises(SigningError) as bad_method:
        sign_request(_KEY, "post", "/x")
    assert bad_method.value.reason == "method_invalid"
    with pytest.raises(SigningError) as bad_path:
        sign_request(_KEY, "POST", "missing-slash")
    assert bad_path.value.reason == "path_invalid"
    with pytest.raises(SigningError) as bad_seq:
        sign_request(_KEY, "POST", "/x", sequence=0)
    assert bad_seq.value.reason == "sequence_invalid"


def test_guard_config_validation():
    with pytest.raises(ValueError):
        ReplayGuard(max_skew_ms=0)
    with pytest.raises(ValueError):
        ReplayGuard(max_skew_ms=True)
    with pytest.raises(ValueError):
        ReplayGuard(nonce_cache_size=-1)


# -- توسعات حدية (دفعة w5 التكميلية) -----------------------------------------

def test_nonce_boundaries_and_charset():
    state, guard = _guard()
    # أقصى طول مسموح للـ nonce = 128 حرفًا.
    max_nonce = "n" * 128
    envelope, _ = _signed(nonce=max_nonce)
    assert verify_request(_KEY, envelope, guard, now_ms=1_000_000).allowed is True
    # طول 129 = رفض صيغة.
    envelope2, _ = _signed(nonce="n" * 129)
    assert verify_request(_KEY, envelope2, guard, now_ms=1_000_001).reasons == ("nonce_invalid",)
    # مسافة أو رموز خارج النمط مرفوضة.
    envelope3, _ = _signed(nonce="bad nonce!!")
    assert verify_request(_KEY, envelope3, guard, now_ms=1_000_002).reasons == ("nonce_invalid",)


def test_sequence_upper_cap_enforced():
    state, guard = _guard()
    # فوق سقف 2**53: رفض صيغة قبل أي مقارنة.
    envelope, _ = _signed(sequence=2 ** 53 + 1)
    assert verify_request(_KEY, envelope, guard, now_ms=1_000_000).reasons == ("sequence_invalid",)
    # على السقف تمامًا: مقبول.
    envelope2, _ = _signed(sequence=2 ** 53, nonce="cap-ok-" + "z" * 22)
    assert verify_request(_KEY, envelope2, guard, now_ms=1_000_000).allowed is True


def test_uppercase_signature_hex_rejected():
    envelope, _ = _signed()
    tampered = dict(envelope)
    tampered["signature"] = envelope["signature"].upper()
    state, guard = _guard()
    assert verify_request(_KEY, tampered, guard, now_ms=1_000_000).reasons == ("signature_invalid",)


def test_timestamp_zero_and_body_bytearray():
    envelope, _ = _signed(timestamp_ms=0)
    state, guard = _guard()
    # طابع 0 خارج نافذة الانحراف بالنسبة لساعة 1_000_000: رفض زمني وليس صيغة.
    assert verify_request(_KEY, envelope, guard, now_ms=1_000_000).reasons == ("timestamp_too_old",)
    # bytearray نصًّا للطلب: مقبول كـ bytes.
    envelope2, body = _signed()
    assert verify_request(_KEY, envelope2, guard, now_ms=1_000_000, body=bytearray(body)).allowed is True


def test_unicode_path_rejected_by_shape():
    envelope, _ = _signed(path="/مسار-عربي")
    state, guard = _guard()
    # الشكل يرفض قبل التوقيع: قانون لا يُبنى أصلًا.
    assert verify_request(_KEY, envelope, guard, now_ms=1_000_000).reasons == ("path_invalid",)


def test_guard_now_fn_used_when_now_ms_omitted():
    state, guard = _guard()
    envelope, _ = _signed(timestamp_ms=1_000_000)
    state["now"] = 1_000_000 + 60_000  # داخل النافذة
    assert verify_request(_KEY, envelope, guard).allowed is True  # بلا now_ms صريح


def test_verdict_helpers():
    ok = Verdict.ok()
    assert ok.allowed and ok.reasons == ("ok",)
    denied = Verdict.deny()
    assert not denied.allowed and denied.reasons == ("denied",)
    multi = Verdict.deny("a", "b")
    assert multi.reasons == ("a", "b")

