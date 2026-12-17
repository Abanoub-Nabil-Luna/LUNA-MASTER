"""اختبارات luna_schema_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_schema_lite import Field, Schema, product_schema, user_schema, validate_many


def test_valid_user():
    schema = user_schema()
    clean, errors = schema.validate({"name": "أحمد", "email": "a@x.com"})
    assert errors == {}
    assert clean["role"] == "user"


def test_missing_required():
    schema = user_schema()
    _clean, errors = schema.validate({"email": "a@x.com"})
    assert errors["name"] == ["مطلوب"]


def test_wrong_type():
    schema = user_schema()
    _clean, errors = schema.validate({"name": 123, "email": "a@x.com"})
    assert any("int" in e or "str" in e for e in errors["name"])


def test_length_bounds():
    field = Field("str", min_len=2, max_len=4)
    assert field.validate("ab") == []
    assert "الطول أقل من 2" in field.validate("a")
    assert "الطول أكبر من 4" in field.validate("abcde")


def test_value_bounds():
    field = Field("int", min_value=0, max_value=10)
    assert field.validate(5) == []
    assert field.validate(-1) != []
    assert field.validate(11) != []


def test_bool_is_not_int():
    field = Field("int")
    assert field.validate(True) != []


def test_choices():
    field = Field("str", choices=["a", "b"])
    assert field.validate("a") == []
    assert field.validate("z") == ["قيمة غير مسموحة"]


def test_pattern():
    field = Field("str", pattern=r"^\d{3}$")
    assert field.validate("123") == []
    assert field.validate("12x") == ["النمط غير مطابق"]


def test_custom_rule():
    field = Field("int", custom=lambda v: v % 2 == 0)
    assert field.validate(4) == []
    assert field.validate(3) == ["فشل القاعدة المخصصة"]


def test_optional_none_passes():
    field = Field("int", required=False)
    assert field.validate(None) == []


def test_schema_extra_fields_flagged():
    schema = user_schema()
    _clean, errors = schema.validate({"name": "س", "email": "a@x.com", "zzz": 1})
    assert "_extra" in errors


def test_schema_non_dict():
    schema = Schema()
    clean, errors = schema.validate([1, 2])
    assert "_root" in errors


def test_product_defaults():
    schema = product_schema()
    clean, errors = schema.validate({"title": "قلم", "price": 5.5})
    assert errors == {}
    assert clean["stock"] == 0
    assert clean["active"] is True


def test_field_unknown_type():
    try:
        Field("blob")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_many():
    schema = user_schema()
    rows = [
        {"name": "أحمد", "email": "a@x.com"},
        {"name": "س", "email": "bad"},
    ]
    clean, failed = validate_many(schema, rows)
    assert len(clean) == 1
    assert failed[0]["index"] == 1


def test_is_valid():
    schema = user_schema()
    assert schema.is_valid({"name": "ليلى", "email": "l@x.com"}) is True
    assert schema.is_valid({"name": ""}) is False
