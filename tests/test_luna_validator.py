"""اختبارات luna_validator — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_validator import (
    Field,
    Schema,
    is_alnum,
    is_digits,
    is_email,
    no_spaces,
)


def test_field_required_ok():
    errors = Field("اسم").required().check("قيمة")
    assert errors == []


def test_field_required_missing():
    errors = Field("اسم").required().check("   ")
    assert errors == ["اسم: مطلوب"]


def test_field_lengths():
    f = Field("كلمة").min_length(3).max_length(5)
    assert f.check("ab") == ["كلمة: أقصر من 3"]
    assert f.check("abcdef") == ["كلمة: أطول من 5"]
    assert f.check("abc") == []


def test_field_pattern():
    f = Field("رمز").pattern(r"^[A-Z]{3}$")
    assert f.check("ABC") == []
    assert f.check("abc") == ["رمز: لا يطابق النمط"]


def test_field_pattern_skips_empty():
    assert Field("رمز").pattern(r"^x$").check("") == []


def test_field_one_of():
    f = Field("لون").one_of(["أحمر", "أزرق"])
    assert f.check("أحمر") == []
    assert f.check("أخضر") == ["لون: قيمة غير مسموحة"]


def test_field_custom():
    f = Field("زوجي").custom(lambda v: int(v) % 2 == 0)
    assert f.check("4") == []
    assert f.check("3") == ["زوجي: فشل التحقق المخصص"]


def test_field_name_required():
    try:
        Field("  ")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_schema_valid():
    schema = (Schema()
              .add(Field("user").required().min_length(2))
              .add(Field("email").required().pattern(
                  r"^[^@\s]+@[^@\s]+\.[^@\s]+$")))
    ok, errors = schema.validate({"user": "عمر", "email": "a@b.com"})
    assert ok is True and errors == []


def test_schema_collects_all_errors():
    schema = (Schema()
              .add(Field("user").required())
              .add(Field("email").required()))
    ok, errors = schema.validate({})
    assert ok is False
    assert len(errors) == 2


def test_schema_rejects_non_field():
    try:
        Schema().add("not-field")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_schema_missing_field_is_none():
    schema = Schema().add(Field("x").required())
    ok, errors = schema.validate(None)
    assert ok is False


def test_is_email():
    assert is_email("a@b.co") is True
    assert is_email("bad@@") is False
    assert is_email("") is False


def test_is_digits():
    assert is_digits("123") is True
    assert is_digits("123", exact=3) is True
    assert is_digits("12", exact=3) is False
    assert is_digits("12a") is False


def test_is_alnum():
    assert is_alnum("ab12") is True
    assert is_alnum("ab 12") is False


def test_no_spaces():
    assert no_spaces("abc") is True
    assert no_spaces("a c") is False
