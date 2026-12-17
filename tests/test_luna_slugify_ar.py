"""اختبارات luna_slugify_ar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_slugify_ar import (
        is_valid_slug,
        slug_unique,
        slugify,
        slugify_with_id,
        unslugify,
)


def test_slugify_latin():
        assert slugify("Hello World!") == "hello-world"


def test_slugify_arabic():
        assert slugify("\u0645\u064f\u062d\u064e\u0645\u064e\u0651\u062d \u0633\u0627\u0645\u0651\u062f") == "\u0645\u062d\u0645\u062d-\u0633\u0627\u0645\u062f"


def test_slugify_max_length():
        assert slugify("abcdef gh", max_length=6) == "abcdef"


def test_slugify_empty():
        assert slugify("!!!") == ""


def test_slugify_with_id():
        assert slugify_with_id("test page", 42) == "test-page-42"


def test_unslugify():
        assert unslugify("a-b-c") == ["a", "b", "c"]
        assert unslugify("--x--") == ["x"]


def test_slug_unique():
        existing = ["post"]
        assert slug_unique("post", existing) == "post-2"
        existing.add("post-2")
        assert slug_unique("post", existing) == "post-3"


def test_is_valid_slug():
        assert is_valid_slug("hello-world") is True
        assert is_valid_slug("-bad-") is False
        assert is_valid_slug("a--b") is False
        assert is_valid_slug("") is False
