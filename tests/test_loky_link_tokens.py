# -*- coding: utf-8 -*-
"""اختبارات رموز الربط المؤقتة (pytest، منطق محلي صرف)."""

from modules.core.loky_link_tokens import LinkToken, LinkTokenStore


def test_issue_and_redeem_once():
    store = LinkTokenStore(ttl_seconds=60)
    token = store.issue("device-abcdef01", now=100.0)
    assert token.expires_at == 160.0
    assert store.redeem(token.value, "device-abcdef01", now=110.0) is True
    # الاستبدال الثاني يفشل: استخدام مرة واحدة
    assert store.redeem(token.value, "device-abcdef01", now=120.0) is False


def test_redeem_wrong_fingerprint_rejected():
    store = LinkTokenStore(ttl_seconds=60)
    token = store.issue("device-abcdef01", now=100.0)
    assert store.redeem(token.value, "device-OTHER9999", now=110.0) is False
    # الرمز الأصلي ما زال صالحًا بعد الرفض
    assert store.redeem(token.value, "device-abcdef01", now=110.0) is True


def test_expired_token_rejected():
    store = LinkTokenStore(ttl_seconds=60)
    token = store.issue("device-abcdef01", now=100.0)
    assert store.redeem(token.value, "device-abcdef01", now=160.0) is False


def test_issue_revokes_previous_for_same_device():
    store = LinkTokenStore(ttl_seconds=60)
    first = store.issue("device-abcdef01", now=100.0)
    second = store.issue("device-abcdef01", now=110.0)
    assert store.redeem(first.value, "device-abcdef01", now=120.0) is False
    assert store.redeem(second.value, "device-abcdef01", now=120.0) is True
    assert store.active_count() == 0


def test_sweep_removes_expired():
    store = LinkTokenStore(ttl_seconds=10)
    for i in range(3):
        store.issue("device-%08d" % i, now=100.0)
    removed = store._sweep(200.0)
    assert removed == 3
    assert store.active_count() == 0


def test_short_fingerprint_rejected():
    store = LinkTokenStore()
    try:
        store.issue("short")
        raise AssertionError("كان يجب رفع ValueError")
    except ValueError:
        pass


def test_max_active_cap():
    store = LinkTokenStore(ttl_seconds=60, max_active=2)
    store.issue("device-aaaaaaaa", now=100.0)
    store.issue("device-bbbbbbbb", now=100.0)
    try:
        store.issue("device-cccccccc", now=100.0)
        raise AssertionError("كان يجب رفع RuntimeError")
    except RuntimeError:
        pass


def test_fingerprint_hash_stable_and_short():
    store = LinkTokenStore()
    h1 = store.fingerprint_hash("device-abcdef01")
    h2 = store.fingerprint_hash("device-abcdef01")
    h3 = store.fingerprint_hash("device-OTHER999")
    assert h1 == h2
    assert h1 != h3
    assert len(h1) == 16
