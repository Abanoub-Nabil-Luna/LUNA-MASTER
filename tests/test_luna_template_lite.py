"""اختبارات luna_template_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_template_lite import extract_variables, render, validate


def test_simple_variable():
    assert render("مرحبًا {{name}}!", {"name": "أحمد"}) == "مرحبًا أحمد!"


def test_missing_variable_empty():
    assert render("Hi {{ghost}}!", {}) == "Hi !"


def test_dotted_path():
    out = render("{{user.name}} عمره {{user.age}}", {"user": {"name": "س", "age": 9}})
    assert out == "س عمره 9"


def test_filters():
    assert render("{{x|upper}}", {"x": "abc"}) == "ABC"
    assert render("{{x|lower}}", {"x": "ABC"}) == "abc"
    assert render("{{x|trim}}", {"x": "  y  "}) == "y"
    assert render("{{x|len}}", {"x": "abcd"}) == "4"
    assert render("{{x|default:بديل}}", {}) == "بديل"


def test_unknown_filter_raises():
    try:
        render("{{x|explode}}", {"x": 1})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_if_block_true():
    out = render("{% if ok %}نعم{% endif %}", {"ok": True})
    assert out == "نعم"


def test_if_block_false():
    out = render("قبل{% if ok %}نعم{% endif %}بعد", {"ok": False})
    assert out == "قبلبعد"


def test_for_block():
    out = render("{% for item in items %}[{{item}}]{% endfor %}",
                 {"items": ["أ", "ب"]})
    assert out == "[أ][ب]"


def test_for_empty():
    out = render("{% for x in items %}X{% endfor %}", {"items": []})
    assert out == ""


def test_for_with_if():
    out = render("{% for u in users %}{% if u.active %}{{u.name}};{% endif %}{% endfor %}",
                 {"users": [{"name": "أ", "active": True}, {"name": "ب", "active": False}]})
    assert out == "أ;"


def test_nested_for():
    out = render("{% for row in rows %}{% for cell in row %}{{cell}}{% endfor %}|{% endfor %}",
                 {"rows": [["1", "2"], ["3", "4"]]})
    assert out == "12|34|"


def test_unbalanced_blocks():
    assert validate("{% if a %}x{% endif %}") is True
    assert validate("{% if a %}x") is False
    assert validate("{% endif %}") is False


def test_extract_variables():
    assert extract_variables("{{a}} و {{b.c}}") == ["a", "b"]


def test_plain_text_passthrough():
    assert render("نص بلا قوالب") == "نص بلا قوالب"
