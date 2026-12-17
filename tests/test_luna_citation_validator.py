"""اختبارات مدقق الإحالات: مطابقة بنيوية حتمية وأكواد دقيقة."""

import pytest

from modules.core.luna_citation_validator import (
    CitationError,
    Reference,
    extract_markers,
    render_validation,
    validate_citations,
)


def _ref(ref_id="1", description="مصدر موثوق"):
    return Reference(ref_id=ref_id, description=description)


# -- التحقق -------------------------------------------------------------------

def test_reference_validation_codes():
    with pytest.raises(CitationError) as bad_id:
        Reference(ref_id="معرف عربي!", description="وصف")
    assert bad_id.value.code == "ref_id_invalid"
    with pytest.raises(CitationError) as long_id:
        Reference(ref_id="x" * 41, description="وصف")
    assert long_id.value.code == "ref_id_invalid"
    with pytest.raises(CitationError) as empty_desc:
        Reference(ref_id="1", description="  ")
    assert empty_desc.value.code == "description_invalid"


def test_healthy_report_passes():
    text = "خلاصة التدقيق [مرجع-1] وفق منهجية موثقة [مرجع-2]."
    report = validate_citations(text, [_ref("1"), _ref("2", "منهجية")])
    assert report.valid
    assert report.cited == ("1", "2")
    assert report.missing_declared == ()
    assert report.unused_declared == ()


def test_missing_declared_and_unused_declared_sorted():
    text = "استشهدت [مرجع-9] ثم [مرجع-1]."
    report = validate_citations(text, [_ref("1"), _ref("5", "وحيد"), _ref("7", "آخر")])
    assert not report.valid
    assert report.missing_declared == ("9",)
    assert report.unused_declared == ("5", "7")


def test_duplicate_markers_and_references():
    text = "تكرار [مرجع-1] وتكرار [مرجع-1] ومرة [مرجع-1]."
    report = validate_citations(text, [_ref("1"), _ref("1", "مكرر")])
    assert not report.valid
    assert report.duplicate_markers == ("1",)
    assert report.duplicate_references == ("1",)


def test_validate_argument_validation():
    with pytest.raises(CitationError) as wrong_type:
        validate_citations(5, [])  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(CitationError) as not_list:
        validate_citations("نص", "مراجع")  # type: ignore[arg-type]
    assert not_list.value.code == "references_invalid"
    with pytest.raises(CitationError) as bad_item:
        validate_citations("نص", ["مرجع"])  # type: ignore[arg-type]
    assert bad_item.value.code == "reference_invalid"


def test_extract_markers_in_order():
    text = "أ [مرجع-b] ثم [مرجع-a] ثم [مرجع-b]."
    assert extract_markers(text) == ("b", "a", "b")
    assert extract_markers("بلا إحالات") == ()
    with pytest.raises(CitationError):
        extract_markers(5)  # type: ignore[arg-type]


# -- العرض الحتمي -------------------------------------------------------------

def test_render_validation_deterministic_arabic():
    text = "تقرير [مرجع-1] بمرجع يتيم [مرجع-2]."
    report = validate_citations(text, [_ref("1"), _ref("3", "يتيم")])
    once = render_validation(report)
    assert once == render_validation(report)
    assert once.startswith("فحص الإحالات — الحكم: غير سليم | مستشهد به: 2 | بلا إعلان: 1 | يتيم: 1")
    assert "! مستشهد به بلا إعلان: 2" in once
    assert "! مرجع معلن بلا استشهاد: 3" in once
    healthy = render_validation(validate_citations("سليم [مرجع-1]", [_ref("1")]))
    assert healthy.startswith("فحص الإحالات — الحكم: سليم")
    with pytest.raises(CitationError):
        render_validation("nope")  # type: ignore[arg-type]
