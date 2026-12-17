"""اختبارات بوابة أسرار الصادر: قرار مغلق، حدود، وعرض حتمي."""

import pytest

from modules.core.luna_secret_scan_gate import (
    GateConfig,
    GateError,
    evaluate,
    render_bundle,
    scan_bundle,
)


class _Opaque:
    """نوع غير قابل للفحص عمدًا."""


# -- قرار الحمولة الواحدة ------------------------------------------------------

def test_clean_payload_allows():
    decision = evaluate({"report": "تقرير عادي بلا أسرار", "count": 3})
    assert decision.allowed
    assert decision.findings == ()
    assert decision.reasons == ()


def test_payload_with_token_blocks():
    decision = evaluate({"note": "المفتاح sk-abcdefghijklmnopqr قيد الاستخدام"})
    assert not decision.allowed
    assert decision.effective_findings


def test_ignore_kinds_lifts_block_but_keeps_raw_findings():
    first = evaluate({"note": "المفتاح sk-abcdefghijklmnopqr"})
    kind = first.effective_findings[0]
    relaxed = evaluate({"note": "المفتاح sk-abcdefghijklmnopqr"}, GateConfig(ignore_kinds=frozenset([kind])))
    assert relaxed.allowed
    assert kind in relaxed.findings          # الخام محفوظ للتدقيق
    assert relaxed.effective_findings == ()


def test_unscannable_payload_blocks_by_default():
    decision = evaluate({"weird": _Opaque()})
    assert not decision.allowed
    assert decision.reasons == ("payload_unscannable",)
    assert decision.effective_findings == ()


def test_unscannable_escape_hatch_is_explicit():
    decision = evaluate({"weird": _Opaque()}, GateConfig(allow_unscannable=True))
    assert decision.allowed
    assert decision.reasons == ("payload_unscannable_ignored",)


def test_cyclic_payload_blocks_without_hanging():
    payload: list = ["safe"]
    payload.append(payload)  # دورة ذاتية
    decision = evaluate(payload)
    assert not decision.allowed
    assert decision.reasons == ("payload_cyclic",)


def test_deep_payload_blocks_at_bound():
    payload: object = "leaf"
    for _ in range(40):
        payload = [payload]
    decision = evaluate(payload)
    assert not decision.allowed
    assert decision.reasons == ("payload_too_deep",)


def test_bad_config_rejected():
    with pytest.raises(GateError) as err:
        GateConfig(ignore_kinds=("not-a-frozenset",))  # type: ignore[arg-type]
    assert err.value.code == "ignore_kinds_invalid"


# -- الكتلة -------------------------------------------------------------------

def test_clean_bundle_allows_with_sorted_decisions():
    report = scan_bundle({"b.txt": "نص سليم", "a.txt": ["سليم", 1]})
    assert report.allowed
    assert [name for name, _ in report.decisions] == ["a.txt", "b.txt"]
    assert report.flagged_files == ()


def test_bundle_blocks_if_any_file_blocks():
    report = scan_bundle({
        "clean.json": {"ok": True},
        "leak.txt": "token gsk_abcdefghijklmnop",
    })
    assert not report.allowed
    assert report.flagged_files == ("leak.txt",)
    rendered = render_bundle(report)
    assert rendered.startswith("بوابة أسرار الصادر — القرار: ممنوع")
    assert "- leak.txt: ممنوع" in rendered
    assert "- clean.json: مسموح" in rendered


def test_oversized_bundle_blocks_whole_without_partial_scan():
    files = {"f{}.txt".format(index): "سليم" for index in range(201)}
    report = scan_bundle(files)
    assert not report.allowed
    assert report.decisions == ()      # لا فحص جزئي صامت
    assert report.total_files == 201


def test_non_mapping_bundle_raises():
    with pytest.raises(GateError) as err:
        scan_bundle(["not", "a", "mapping"])  # type: ignore[arg-type]
    assert err.value.code == "bundle_not_mapping"


def test_non_string_file_name_raises():
    with pytest.raises(GateError) as err:
        scan_bundle({3: "سليم"})  # type: ignore[dict-item]
    assert err.value.code == "file_name_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_clean_bundle_deterministic_arabic():
    report = scan_bundle({"a.txt": "سليم", "b.txt": {"n": 1}})
    once = render_bundle(report)
    twice = render_bundle(report)
    assert once == twice
    assert once.startswith("بوابة أسرار الصادر — القرار: مسموح | ملفات: 2")
    with pytest.raises(GateError):
        render_bundle("nope")  # type: ignore[arg-type]


def test_render_unscannable_block_line():
    report = scan_bundle({"bin.dat": _Opaque()})
    rendered = render_bundle(report)
    assert "حمولة-غير-قابلة-للفحص" in rendered
