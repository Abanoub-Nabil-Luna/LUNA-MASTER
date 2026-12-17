"""اختبارات luna_template_render — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_template_render import (
    find_placeholders,
    missing_keys,
    render,
    render_lines,
    render_safe,
)


def test_render():
    assert render("Hello {{name}}", {"name": "علي"}) == "Hello علي"
    assert render("{{a}}+{{b}}", {"a": 1, "b": 2}) == "1+2"
    assert render("no vars", {}) == "no vars"


def test_render_missing():
    try:
        render("{{x}}", {})
        assert False
    except KeyError:
        pass


def test_placeholders():
    assert find_placeholders("{{a}} {{b}} {{a}}") == ["a", "b", "a"]
    assert find_placeholders("plain") == []


def test_missing_keys():
    assert missing_keys("{{a}} {{c}}", {"a": 1}) == ["c"]


def test_render_safe():
    assert render_safe("Hi {{name}}", {}, default="guest") == "Hi guest"


def test_render_lines():
    lines = render_lines(["{{x}}", "y={{x}}"], {"x": 7})
    assert lines == ["7", "y=7"]
