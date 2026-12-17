"""luna_row_validate — فاحص الصفوف.

قواعد تحقق لصفوف الجداول. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def validate_row(row, rules):
        "يطبق قواعد صف؛ rules: [(حقل, دالة فحص, رسالة)]."
        errors = []
        for field, checker, message in rules:
                value = row.get(field)
                if not checker(value):
                        errors.append(field + ": " + message)
        return errors


def validate_rows(rows, rules):
        "أخطاء كل صف مرقمة."
        all_errors = {}
        for index, row in enumerate(rows):
                errors = validate_row(row, rules)
                if errors:
                        all_errors[index] = errors
        return all_errors


def required_not_empty(value):
        "القيمة مطلوبة غير فارغة."
        return value is not None and value != ""


def is_positive_number(value):
        "عدد موجب."
        return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def is_nonempty_text(value):
        "نص غير فارغ بعد التقليم."
        return isinstance(value, str) and value.strip() != ""


def rows_pass(rows, rules):
        "هل كل الصفوف سليمة؟"
        return not validate_rows(rows, rules)


__all__ = [
        "validate_row", "validate_rows", "required_not_empty",
        "is_positive_number", "is_nonempty_text", "rows_pass",
]
