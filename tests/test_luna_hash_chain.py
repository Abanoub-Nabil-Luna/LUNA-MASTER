"""اختبارات السلسلة المتسلسلة: إلحاق محكم، كشف عبث دقيق، وعرض حتمي."""

import dataclasses

import pytest

from modules.core.luna_hash_chain import (
    HashChain,
    HashChainError,
    entry_digest,
    render_chain,
)


def _append_ok(chain, kind="note", payload="حدث مسجل", at_ms=10):
    return chain.append(kind, payload=payload, at_ms=at_ms)


# -- الإلحاق ------------------------------------------------------------------

def test_append_links_entries_and_head_moves():
    chain = HashChain()
    first = _append_ok(chain, at_ms=1)
    second = _append_ok(chain, kind="approval", payload="موافقة مالك", at_ms=2)
    assert first.index == 0 and second.index == 1
    assert second.digest != first.digest
    expected = entry_digest(first.digest, "approval", "موافقة مالك", 2)
    assert second.digest == expected
    assert chain.head_digest() == second.digest


def test_append_validation_codes():
    chain = HashChain()
    cases = [
        ("unknown_kind", "نص", 0, "kind_invalid"),
        ("note", "", 0, "payload_invalid"),
        ("note", "س" * 20_001, 0, "payload_too_long"),
        ("note", "نص", -1, "time_invalid"),
    ]
    for kind, payload, at_ms, expected in cases:
        with pytest.raises(HashChainError) as err:
            chain.append(kind, payload=payload, at_ms=at_ms)
        assert err.value.code == expected


def test_capacity_full():
    chain = HashChain()
    with pytest.raises(HashChainError) as err:
        for index in range(2001):
            chain.append("note", payload="ح{}".format(index), at_ms=index)
    assert err.value.code == "capacity_full"
    assert len(chain) == 2000


# -- التحقق -------------------------------------------------------------------

def test_verify_healthy_chain():
    chain = HashChain()
    for index in range(5):
        chain.append("state_snapshot", payload="حالة {}".format(index), at_ms=index)
    healthy, broken_at = chain.verify()
    assert healthy and broken_at is None


def test_verify_pinpoints_tampered_entry():
    chain = HashChain()
    chain.append("note", payload="أصل", at_ms=1)
    chain.append("note", payload="ثاني", at_ms=2)
    chain.append("note", payload="ثالث", at_ms=3)
    # عبث رجعي في الحمولة الثانية: السلسلة تنكسر عند الإدخال 1 فصاعدًا.
    tampered = list(chain.entries())
    forged = dataclasses.replace(tampered[1], payload="معدّل")
    tampered[1] = forged
    broken = HashChain()
    broken._entries = list(tampered)  # فحص التحقق فقط، بلا إعادة بناء
    healthy, broken_at = broken.verify()
    assert not healthy
    assert broken_at == 1


def test_verify_empty_chain_is_healthy():
    healthy, broken_at = HashChain().verify()
    assert healthy and broken_at is None
    assert HashChain().head_digest() == "0" * 64


# -- العرض الحتمي -------------------------------------------------------------

def test_render_chain_deterministic_arabic():
    chain = HashChain()
    chain.append("export", payload="تصدير أول", at_ms=5)
    chain.append("rollback", payload="تراجع", at_ms=6)
    once = render_chain(chain)
    assert once == render_chain(chain)
    assert once.startswith("سلسلة الحالة — إدخالات: 2 | الحكم: سليمة")
    assert "- [1] rollback @ 6" in once
    with pytest.raises(HashChainError):
        render_chain("nope")  # type: ignore[arg-type]


def test_render_broken_chain_verdict():
    chain = HashChain()
    chain.append("note", payload="سليم", at_ms=1)
    tampered = list(chain.entries())
    tampered[0] = dataclasses.replace(tampered[0], payload="مزوّر")
    broken = HashChain()
    broken._entries = tampered
    rendered = render_chain(broken)
    assert "الحكم: مكسورة عند: 0" in rendered
