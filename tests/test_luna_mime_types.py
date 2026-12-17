"""اختبارات luna_mime_types — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mime_types import (
    category_of,
    from_extension,
    from_filename,
    guess_extension,
    is_audio,
    is_image,
    is_textual,
    is_video,
    parse_mime,
    with_charset,
)


def test_from_extension():
    assert from_extension("png") == "image/png"
    assert from_extension(".PDF") == "application/pdf"
    assert from_extension("unknownext") == "application/octet-stream"


def test_from_extension_empty():
    try:
        from_extension("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_filename():
    assert from_filename("photo.JPG") == "image/jpeg"
    assert from_filename("archive.tar.gz") == "application/gzip"
    assert from_filename("README") == "application/octet-stream"


def test_guess_extension():
    assert guess_extension("image/png") == "png"
    assert guess_extension("text/plain") == "txt"
    assert guess_extension("made/up") is None


def test_is_textual():
    assert is_textual("text/plain") is True
    assert is_textual("application/json") is True
    assert is_textual("image/png") is False


def test_is_image_video_audio():
    assert is_image("image/webp") is True
    assert is_video("video/mp4") is True
    assert is_audio("audio/mpeg") is True
    assert is_image("text/html") is False


def test_with_charset():
    out = with_charset("text/html")
    assert out == "text/html; charset=utf-8"
    out2 = with_charset("image/png")
    assert out2 == "image/png"


def test_parse_mime():
    main, params = parse_mime('text/html; charset="utf-8"; level=1')
    assert main == "text/html"
    assert params["charset"] == "utf-8"
    assert params["level"] == "1"


def test_category_of():
    assert category_of("application/json") == "application"
    assert category_of("text/plain; charset=x") == "text"


def test_category_of_bad():
    try:
        category_of("noseparator")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_known_pairs_consistent():
    for ext, mime in (("json", "application/json"), ("csv", "text/csv")):
        assert from_extension(ext) == mime
        assert guess_extension(mime) is not None
