"""اختبارات luna_slugify — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_slugify import (
    batch_slugs,
    camel_to_slug,
    denormalize,
    slugify,
    slugify_unique,
    transliterate_arabic,
    validate_slug,
)


def test_transliterate():
    assert transliterate_arabic("مرحبا") == "mrhba"
    assert transliterate_arabic("الخير") == "alkhyr"


def test_slugify_arabic():
    assert slugify("دليل الاستخدام!") == "dliel-alastkhdam"


def test_slugify_english():
    assert slugify("Getting Started (v2)!") == "getting-started-v2"


def test_slugify_custom_separator():
    assert slugify("hello world", separator="_") == "hello_world"


def test_slugify_no_lowercase():
    assert slugify("Hello World", lowercase=False) == "Hello-World"


def test_slugify_max_length():
    slug = slugify("a very long title here", max_length=10)
    assert len(slug) <= 10
    assert not slug.endswith("-")


def test_slugify_max_length_invalid():
    try:
        slugify("x", max_length=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_slugify_empty_separator():
    try:
        slugify("x", separator="")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_slugify_unique():
    assert slugify_unique("post", ["post"]) == "post-2"
    assert slugify_unique("post", ["post", "post-2"]) == "post-3"
    assert slugify_unique("other", ["post"]) == "other"


def test_batch_slugs():
    got = batch_slugs(["post", "post", "Post"])
    assert got == ["post", "post-2", "post-3"]


def test_validate_slug():
    assert validate_slug("hello-world-123") is True
    assert validate_slug("Hello World") is False
    assert validate_slug("-bad-") is False
    assert validate_slug("") is False
    assert validate_slug("a" * 100, max_length=80) is False


def test_denormalize():
    assert denormalize("hello-world") == ["hello", "world"]
    assert denormalize("") == []


def test_camel_to_slug():
    assert camel_to_slug("getUserProfile") == "get-user-profile"
