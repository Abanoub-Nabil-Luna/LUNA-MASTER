# -*- coding: utf-8 -*-
"""اختبارات أنواع المرفقات (pytest)."""

from modules.core.loky_link_attach_types import (
    ALLOWED_TYPES,
    MAX_ATTACHMENT_BYTES,
    TypeVerdict,
    check_type,
    extension_of,
)


def test_extension_extraction():
    assert extension_of("photo.JPG") == "jpg"
    assert extension_of("a.b.c.png") == "png"
    assert extension_of("noext") == ""
    assert extension_of("") == ""


def test_accepts_image():
    v = check_type("photo.jpg", 100_000, head=b"\xff\xd8\xff...")
    assert v.allowed and v.mime == "image/jpeg"


def test_accepts_pdf_no_head():
    v = check_type("doc.pdf", 500_000)
    assert v.allowed and v.mime == "application/pdf"


def test_rejects_unknown_extension():
    v = check_type("script.exe", 100)
    assert not v.allowed
    assert "غير معتمد" in v.reason


def test_rejects_no_extension():
    v = check_type("README", 100)
    assert not v.allowed


def test_rejects_bad_size():
    assert not check_type("a.png", 0).allowed
    assert not check_type("a.png", -5).allowed


def test_per_type_limits():
    # نص محدود بـ2MB
    assert not check_type("notes.txt", 3 * 1024 * 1024).allowed
    # صورة مسموحة حتى 20MB
    assert check_type("big.png", 19 * 1024 * 1024).allowed
    assert not check_type("huge.png", 21 * 1024 * 1024).allowed


def test_magic_mismatch_rejected():
    v = check_type("fake.png", 100, head=b"NOTPNG...")
    assert not v.allowed
    assert "توقيع" in v.reason


def test_magic_absent_ok():
    assert check_type("maybe.png", 100, head=b"").allowed


def test_bad_names():
    assert not check_type("", 10).allowed
    assert not check_type("a" * 256, 10).allowed
    assert not check_type("a/b.png", 10).allowed
    assert not check_type("a\\b.png", 10).allowed


def test_allowed_table_sane():
    assert "exe" not in ALLOWED_TYPES
    assert "apk" not in ALLOWED_TYPES
    assert MAX_ATTACHMENT_BYTES == 20 * 1024 * 1024
    assert all(m for m, _ in ALLOWED_TYPES.values())


def test_verdict_frozen():
    v = TypeVerdict(False, reason="x")
    try:
        v.allowed = True  # type: ignore[misc]
        raised = False
    except Exception:
        raised = True
    assert raised
