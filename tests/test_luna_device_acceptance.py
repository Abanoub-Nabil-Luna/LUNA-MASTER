"""اختبارات مكتبة أدلة قبول الجهاز: تحقق الفحوص، الأحكام، النضارة، والدمج."""

import pytest

from modules.core.luna_device_acceptance import (
    AcceptanceCheck,
    AcceptanceSession,
    AcceptanceStatus,
    SessionError,
    render_acceptance_report,
)


class FakeClock:
    def __init__(self, start: int = 10_000_000) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now


DIGEST_A = "a" * 64
DIGEST_B = "b" * 64

_REQUIRED = [(60, "live_registry"), (60, "runtime_rows"), (4, "pairing")]


def _session(**kwargs):
    clock = FakeClock()
    base = dict(machine_tag="desktop-01", required=_REQUIRED, clock_ms=clock)
    base.update(kwargs)
    return AcceptanceSession(**base), clock


def _check(system, name, status="passed", digest=DIGEST_A, detail="", ran=9_000_000, machine="desktop-01"):
    return AcceptanceCheck(
        system_number=system,
        check_name=name,
        status=AcceptanceStatus(status),
        ran_at_ms=ran,
        machine_tag=machine,
        output_digest=digest,
        detail=detail,
    )


def _fill(session, *, statuses=None):
    """يسجل كل الفحوص المطلوبة: كلها نجاح افتراضيًا."""
    statuses = statuses or {}
    for system, name in _REQUIRED:
        status = statuses.get(name, "passed")
        digest = DIGEST_A if status == "passed" else None
        detail = "رُفض الاتصال" if status == "failed" else ("محجوب بلا عتاد" if status == "skipped" else "")
        session.add_check(_check(system, name, status=status, digest=digest, detail=detail))


# -- تحقق الفحص ------------------------------------------------------------

def test_passed_check_requires_digest():
    with pytest.raises(SessionError) as no_digest:
        _check(60, "live_registry", digest=None)
    assert no_digest.value.reason == "passed_requires_digest"


def test_skipped_and_failed_require_documented_detail():
    with pytest.raises(SessionError) as skip:
        _check(60, "live_registry", status="skipped", digest=None, detail="")
    assert skip.value.reason == "skipped_requires_detail"
    with pytest.raises(SessionError) as fail:
        _check(60, "live_registry", status="failed", digest=None, detail="")
    assert fail.value.reason == "failed_requires_detail"
    ok_skip = _check(60, "live_registry", status="skipped", digest=None, detail="لا عتاد")
    assert ok_skip.detail == "لا عتاد"


def test_check_field_validation():
    with pytest.raises(SessionError) as bad_system:
        _check(61, "live_registry")
    assert bad_system.value.reason == "system_number_invalid"
    with pytest.raises(SessionError) as bad_name:
        _check(60, "BAD NAME!")
    assert bad_name.value.reason == "check_name_invalid"
    with pytest.raises(SessionError) as bad_digest:
        _check(60, "live_registry", digest="XYZ")
    assert bad_digest.value.reason == "digest_invalid"
    with pytest.raises(SessionError) as bad_tag:
        _check(60, "live_registry", machine="جهاز!")
    assert bad_tag.value.reason == "machine_tag_invalid"
    with pytest.raises(SessionError) as str_status:
        AcceptanceCheck(
            system_number=60, check_name="ok", status="passed",
            ran_at_ms=1, machine_tag="m", output_digest=DIGEST_A,
        )
    assert str_status.value.reason == "status_not_enum"


# -- الجلسة والنطاق ----------------------------------------------------------

def test_add_check_scope_and_duplicate_rules():
    session, _ = _session()
    # فحص خارج القائمة المطلوبة = رفض.
    with pytest.raises(SessionError) as out:
        session.add_check(_check(8, "study_suite"))
    assert out.value.reason == "check_out_of_scope"
    session.add_check(_check(60, "live_registry"))
    with pytest.raises(SessionError) as dup:
        session.add_check(_check(60, "live_registry"))
    assert dup.value.reason == "check_duplicate"
    # وسم جهاز مختلف مرفوض.
    with pytest.raises(SessionError) as other:
        session.add_check(_check(4, "pairing", machine="laptop-02"))
    assert other.value.reason == "machine_tag_mismatch"


def test_session_config_validation():
    with pytest.raises(SessionError) as empty:
        AcceptanceSession(machine_tag="m", required=[])
    assert empty.value.reason == "required_empty"
    with pytest.raises(SessionError) as dup_req:
        AcceptanceSession(machine_tag="m", required=[(60, "a"), (60, "a")])
    assert dup_req.value.reason == "required_duplicate"
    with pytest.raises(SessionError) as bad_age:
        _session(max_age_days=0)
    assert bad_age.value.reason == "max_age_invalid"


# -- الأحكام -----------------------------------------------------------------

def test_verdict_passes_only_when_all_required_fresh():
    session, clock = _session()
    assert session.verdict().status == "incomplete"  # لا فحوص بعد
    _fill(session)
    assert session.verdict().status == "passed"
    assert session.verdict().reasons == ("ok",)


def test_verdict_failed_and_incomplete_and_skipped():
    session, _ = _session()
    _fill(session, statuses={"runtime_rows": "failed"})
    verdict = session.verdict()
    assert verdict.status == "failed"
    assert verdict.failing == ("60#runtime_rows",)

    session2, _ = _session()
    _fill(session2, statuses={"pairing": "skipped"})
    verdict2 = session2.verdict()
    assert verdict2.status == "incomplete"
    assert verdict2.skipped == ("4#pairing",)
    assert "skipped_present" in verdict2.reasons  # موثق لكنه ليس نجاحًا

    session3, _ = _session()
    _fill(session3, statuses={"pairing": "skipped", "runtime_rows": "failed"})
    assert session3.verdict().status == "failed"  # الإخفاق يغلب


def test_freshness_window_boundary():
    session, clock = _session(max_age_days=30)
    # نافذة يوم واحد = 86_400_000 ms؛ فرق الفحوص عن الساعة 1_000_000 فقط → داخل النافذة.
    session_day, clock_day = _session(max_age_days=1)
    _fill(session_day)
    assert session_day.verdict().status == "passed"
    clock_day.now = 9_000_000 + 86_400_000  # تمامًا على الحد
    assert session_day.verdict().status == "passed"  # الحد بالتساوي ليس قديمًا
    clock_day.now = 9_000_000 + 86_400_000 + 1
    verdict = session_day.verdict()
    assert verdict.status == "incomplete"
    assert verdict.stale == ("4#pairing",)


def test_get_and_unknown_lookup():
    session, _ = _session()
    session.add_check(_check(60, "live_registry"))
    assert session.get(60, "live_registry").output_digest == DIGEST_A
    with pytest.raises(SessionError) as unknown:
        session.get(4, "pairing")
    assert unknown.value.reason == "check_unknown"


# -- الدمج -------------------------------------------------------------------

def test_merge_combines_disjoint_sessions():
    a, _ = _session()
    b, _ = _session()
    a.add_check(_check(60, "live_registry"))
    b.add_check(_check(4, "pairing"))
    merged = a.merge(b)
    assert merged.size == 2
    assert merged.get(4, "pairing").output_digest == DIGEST_A
    assert merged.machine_tag == "desktop-01"


def test_merge_refuses_conflicting_digests():
    a, _ = _session()
    b, _ = _session()
    a.add_check(_check(60, "live_registry", digest=DIGEST_A))
    b.add_check(_check(60, "live_registry", digest=DIGEST_B))
    assert a.conflicts_with(b) == ((60, "live_registry"),)
    with pytest.raises(SessionError) as conflict:
        a.merge(b)
    assert conflict.value.reason == "merge_conflict"
    # نفس البصمة: لا تعارض (فحص مكرر بلا خلاف).
    b2, _ = _session()
    b2.add_check(_check(60, "live_registry", digest=DIGEST_A))
    assert a.conflicts_with(b2) == ()


def test_merge_refuses_other_machine():
    a, _ = _session()
    b, _ = _session(machine_tag="laptop-02")
    with pytest.raises(SessionError) as mismatch:
        a.merge(b)
    assert mismatch.value.reason == "machine_tag_mismatch"


# -- التقرير والعرض -----------------------------------------------------------

def _full_report():
    session, _ = _session()
    _fill(session)
    return session.report()


def test_report_shape_and_determinism():
    first = _full_report()
    second = _full_report()
    assert first == second
    assert first["machine_tag"] == "desktop-01"
    assert first["required_total"] == 3
    assert first["recorded"] == 3
    assert first["verdict"] == "passed"
    assert first["by_status"] == {"passed": 3, "failed": 0, "skipped": 0}
    # الفرز حتمي: نظام ثم اسم — الأنظمة 4 ثم 60 مرتين بأسمائها المرتبة.
    assert [(c["system_number"], c["check_name"]) for c in first["checks"]] == [
        (4, "pairing"), (60, "live_registry"), (60, "runtime_rows"),
    ]


def test_render_report_deterministic_arabic():
    report = _full_report()
    once = render_acceptance_report(report)
    twice = render_acceptance_report(report)
    assert once == twice
    assert "قبول الجهاز: desktop-01 — الحكم: مقبول" in once
    assert "نجح" in once
    assert "#{}/pairing نجح [aaaaaaaaaaaa]".format(4) in once


# -- توسعات حدية (دفعة تكميلية) ------------------------------------------------

def test_only_skipped_is_incomplete_not_failed():
    session, _ = _session()
    _fill(session, statuses={"live_registry": "skipped", "runtime_rows": "skipped", "pairing": "skipped"})
    verdict = session.verdict()
    assert verdict.status == "incomplete"
    assert verdict.failing == ()
    assert len(verdict.skipped) == 3


def test_bool_system_number_rejected():
    # bool عدد صحيح في بايثون: يجب رفضه صراحةً.
    with pytest.raises(SessionError) as bool_system:
        _check(True, "live_registry")
    assert bool_system.value.reason == "system_number_invalid"


def test_render_unknown_status_and_verdict_passthrough():
    report = {"machine_tag": "m", "verdict": "future-verdict", "checks": [
        {"system_number": 60, "check_name": "ok", "status": "odd-status", "output_digest": None},
    ]}
    rendered = render_acceptance_report(report)
    assert "future-verdict" in rendered   # رموز مجهولة تُعرض كما هي
    assert "odd-status" in rendered


def test_merge_then_fill_works_on_merged_session():
    a, _ = _session()
    b, _ = _session()
    a.add_check(_check(60, "live_registry"))
    b.add_check(_check(4, "pairing"))
    merged = a.merge(b)
    merged.add_check(_check(60, "runtime_rows"))
    assert merged.verdict().status == "passed"  # اكتملت القائمة بعد الدمج


def test_render_rejects_malformed_reports():
    with pytest.raises(SessionError) as not_object:
        render_acceptance_report("nope")
    assert not_object.value.reason == "report_not_object"
    with pytest.raises(SessionError) as missing:
        render_acceptance_report({"machine_tag": "m"})
    assert missing.value.reason == "report_missing_key"
    with pytest.raises(SessionError) as bad_records:
        render_acceptance_report({"machine_tag": "m", "verdict": "passed", "checks": "nope"})
    assert bad_records.value.reason == "report_shape_invalid"
    with pytest.raises(SessionError) as bad_item:
        render_acceptance_report({"machine_tag": "m", "verdict": "passed", "checks": [{"x": 1}]})
    assert bad_item.value.reason == "report_record_invalid"

