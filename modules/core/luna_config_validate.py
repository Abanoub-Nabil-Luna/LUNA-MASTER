"""luna_config_validate — فاحص الإعدادات.

تحقق من قيم الإعدادات بقواعد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate_rules(config, rules):
        "يطبق قواعد؛ rules: {مفتاح: (نوع, مطلوب)}."
        errors = []
        for key, (expected_type, required) in rules.items():
                if key not in config:
                        if required:
                                errors.append(key + ": missing")
                        continue
                value = config[key]
                if expected_type is int and isinstance(value, bool):
                        errors.append(key + ": wrong type")
                elif not isinstance(value, expected_type):
                        errors.append(key + ": wrong type")
        return errors


def check_bounds(config, bounds):
        "يفحص مدى الأرقام؛ bounds: {مفتاح: (أدنى, أقصى)}."
        errors = []
        for key, (low, high) in bounds.items():
                value = config.get(key)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                        if not (low <= value <= high):
                                errors.append(key + ": out of bounds")
        return errors


def required_keys_present(config, keys):
        "هل كل المفاتيح المطلوبة موجودة؟"
        return [key for key in keys if key not in config]


def normalize_defaults(config, defaults):
        "يملأ الناقص من الافتراضيات دون تعديل الموجود."
        merged = dict(defaults)
        merged.update(config)
        return merged


def dump_sorted(config):
        "أسطر مفتاح=قيمة مرتبة."
        return [str(key) + "=" + str(config[key]) for key in sorted(config)]


__all__ = [
        "validate_rules", "check_bounds", "required_keys_present",
        "normalize_defaults", "dump_sorted",
]
