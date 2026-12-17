"""luna_schema_lite — تحقق مخططات خفيف للقواميس.

أنواع، مطلوب/اختياري، قيم افتراضية، وقواعد مخصصة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


TYPES = {
    "str": str,
    "int": int,
    "float": (int, float),
    "bool": bool,
    "list": list,
    "dict": dict,
    "any": object,
}


class Field:
    "تعريف حقل واحد في المخطط."

    def __init__(self, type_="any", required=True, default=None, min_len=None,
                 max_len=None, min_value=None, max_value=None, choices=None,
                 pattern=None, custom=None):
        if type_ not in TYPES:
            raise ValueError("unknown type: " + str(type_))
        self.type = type_
        self.required = bool(required)
        self.default = default
        self.min_len = min_len
        self.max_len = max_len
        self.min_value = min_value
        self.max_value = max_value
        self.choices = choices
        self.pattern = pattern
        self.custom = custom

    def validate(self, value):
        "يتحقق من قيمة ويرجع قائمة أخطاء."
        errors = []
        if value is None:
            if self.required:
                errors.append("مطلوب")
            return errors
        expected = TYPES[self.type]
        if self.type == "int" and isinstance(value, bool):
            errors.append("النوع يجب أن يكون int")
            return errors
        if self.type != "any" and not isinstance(value, expected):
            errors.append("النوع يجب أن يكون " + self.type)
            return errors
        if self.type in ("str", "list"):
            if self.min_len is not None and len(value) < self.min_len:
                errors.append("الطول أقل من " + str(self.min_len))
            if self.max_len is not None and len(value) > self.max_len:
                errors.append("الطول أكبر من " + str(self.max_len))
        if self.type in ("int", "float") and not isinstance(value, bool):
            if self.min_value is not None and value < self.min_value:
                errors.append("أقل من الحد " + str(self.min_value))
            if self.max_value is not None and value > self.max_value:
                errors.append("أكبر من الحد " + str(self.max_value))
        if self.choices is not None and value not in self.choices:
            errors.append("قيمة غير مسموحة")
        if self.pattern is not None and self.type == "str":
            import re as _re
            if not _re.match(self.pattern, value):
                errors.append("النمط غير مطابق")
        if self.custom is not None:
            try:
                if not self.custom(value):
                    errors.append("فشل القاعدة المخصصة")
            except Exception as exc:
                errors.append("خطأ في القاعدة المخصصة: " + str(exc))
        return errors


class Schema:
    "مخطط كامل لقاموس."

    def __init__(self, fields=None):
        self.fields = dict(fields or {})

    def add(self, name, field):
        "يضيف حقلًا."
        if not isinstance(field, Field):
            raise ValueError("field must be a Field")
        self.fields[name] = field
        return self

    def validate(self, data):
        "يتحقق من قاموس؛ يرجع (نظيف، أخطاء)."
        if not isinstance(data, dict):
            return {}, {"_root": ["البيانات يجب أن تكون قاموسًا"]}
        clean = {}
        errors = {}
        for name, field in self.fields.items():
            value = data.get(name)
            field_errors = field.validate(value)
            if field_errors:
                errors[name] = field_errors
            elif value is None and field.default is not None:
                clean[name] = field.default
            elif value is not None:
                clean[name] = value
        extra = set(data.keys()) - set(self.fields.keys())
        if extra:
            errors["_extra"] = ["حقول غير معرفة: " + ", ".join(sorted(extra))]
        return clean, errors

    def is_valid(self, data):
        "تحقق منطقي فقط."
        _clean, errors = self.validate(data)
        return not errors


def user_schema():
    "مخطط مستخدم نموذجي."
    return Schema({
        "name": Field("str", required=True, min_len=2, max_len=50),
        "email": Field("str", required=True, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
        "age": Field("int", required=False, min_value=0, max_value=130),
        "role": Field("str", required=False, default="user", choices=["user", "admin"]),
        "tags": Field("list", required=False, max_len=5),
    })


def product_schema():
    "مخطط منتج نموذجي."
    return Schema({
        "title": Field("str", required=True, min_len=1),
        "price": Field("float", required=True, min_value=0),
        "stock": Field("int", required=False, default=0, min_value=0),
        "active": Field("bool", required=False, default=True),
    })


def validate_many(schema, items):
    "يتحقق من قائمة سجلات ويرجع (نظيفة، فاشلة)."
    clean_rows = []
    failed = []
    for index, item in enumerate(items):
        clean, errors = schema.validate(item)
        if errors:
            failed.append({"index": index, "errors": errors})
        else:
            clean_rows.append(clean)
    return clean_rows, failed


__all__ = [
    "TYPES", "Field", "Schema", "user_schema", "product_schema",
    "validate_many",
]
