"""اختبارات منظّف النصوص: محارف تحكم، حقن، قطع، وأحكام حتمية."""

import pytest

from modules.core.luna_text_sanitizer import (
    SanitizeError,
    is_printable_arabic_safe,
    render_report,
    sanitize,
    sanitize_line,
)


def test_control_chars_removed_and_counted():
    report = sanitize("سليم\x00وثاني\x07نص")
    assert report.clean == "سليموثاني" + "نص"
    assert report.removed_control_chars == 2
    assert report.changed and not report.truncated


def test_shell_and_markdown_and_html_neutralized():
    shell = sanitize("احسب $(rm -rf /) الآن")
    assert shell.neutralized_patterns == 1
    assert "$(rm -rf /)" not in shell.clean and "[معطَّل]" in shell.clean
    image = sanitize("صورة خارجية ![x](https://evil.example/p.png)")
    assert "https://evil.example" not in image.clean
    html = sanitize("<script>alert(1)</script> نص")
    assert "<script>" not in html.clean and "[معطَّل]" in html.clean


def test_backtick_pattern_neutralized():
    report = sanitize("نفّذ \x60whoami\x60 من فضلك")
    assert "\x60whoami\x60" not in report.clean
    assert report.neutralized_patterns == 1


def test_crlf_normalized():
    report = sanitize("سطر أول\r\nسطر ثانٍ\rثالث")
    assert "\r" not in report.clean
    assert report.clean == "سطر أول\nسطر ثانٍ\nثالث"


def test_truncation_with_explicit_marker():
    report = sanitize("س" * 500, max_length=100)
    assert report.truncated
    assert report.clean.endswith("…[قطع]")
    intact = sanitize("س" * 50, max_length=100)
    assert not intact.truncated and intact.clean == "س" * 50


def test_sanitize_validation_codes():
    with pytest.raises(SanitizeError) as wrong_type:
        sanitize(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(SanitizeError) as bad_limit:
        sanitize("نص", max_length=0)
    assert bad_limit.value.code == "max_length_invalid"


def test_sanitize_line_flattens_newlines():
    line = sanitize_line("رأس\nجدول\r\nطويل")
    assert "\n" not in line
    assert line == "رأس جدول طويل"


def test_is_printable_arabic_safe_check_only():
    assert is_printable_arabic_safe("نص سليم تمامًا")
    assert not is_printable_arabic_safe("نص\x1b[31m ملون")
    assert not is_printable_arabic_safe("خبيث $(id)")
    with pytest.raises(SanitizeError):
        is_printable_arabic_safe(5)  # type: ignore[arg-type]


def test_render_report_deterministic_arabic():
    clean = render_report(sanitize("نص نظيف"))
    assert clean == "تنظيف النص — الحكم: نظيف | محارف محذوفة: 0 | أنماط معطلة: 0 | قطع: لا"
    treated = render_report(sanitize("نص\x00 محقون $(id)"))
    assert treated == render_report(sanitize("نص\x00 محقون $(id)"))
    assert treated.startswith("تنظيف النص — الحكم: عولج | محارف محذوفة: 1 | أنماط معطلة: 1 | قطع: لا")
    with pytest.raises(SanitizeError):
        render_report("nope")  # type: ignore[arg-type]
