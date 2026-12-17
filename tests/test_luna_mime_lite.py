"""اختبارات luna_mime_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mime_lite import (
    category,
    describe,
    from_extension,
    guess,
    is_binary,
    is_text,
    known_extensions,
    known_types,
    to_extension,
)


def test_from_extension():
    assert from_extension("png") == "image/png"
    assert from_extension(".PNG") == "image/png"
    assert from_extension("json") == "application/json"


def test_from_extension_unknown():
    assert from_extension("zzz9") is None
    assert from_extension("") is None


def test_guess():
    assert guess("photo.jpg") == "image/jpeg"
    assert guess("archive.tar.gz") == "application/gzip"
    assert guess("noext") is None


def test_to_extension():
    assert to_extension("image/png") == "png"
    assert to_extension("application/json") == "json"
    assert to_extension("made/up") is None


def test_category():
    assert category("text/plain") == "text"
    assert category("image/png") == "image"
    assert category("audio/mpeg") == "audio"
    assert category("video/mp4") == "video"
    assert category("font/woff2") == "font"
    assert category("application/zip") == "archive"
    assert category("application/pdf") == "document"
    assert category("x/unknown") == "other"


def test_is_text_binary():
    assert is_text("text/plain") is True
    assert is_binary("image/png") is True
    assert is_text("image/png") is False


def test_known_extensions():
    exts = known_extensions()
    assert "py" in exts and "html" in exts


def test_known_types():
    types = known_types()
    assert "image/png" in types
    assert None not in types


def test_describe():
    assert "صورة" in describe("cat.png")
    assert "غير معروف" in describe("blob.xyzzy")


def test_describe_text():
    assert "نصي" in describe("notes.txt")
