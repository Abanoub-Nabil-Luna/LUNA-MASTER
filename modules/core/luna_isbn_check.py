"""luna_isbn_check — تحقق ISBN-10 و ISBN-13 وتحويل بينهما.

مع تنظيف الشرطات والمسافات وفحص الأرقام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def clean(text):
    """يزيل الشرطات والمسافات ويوحّد المحارف."""
    return str(text or "").replace("-", "").replace(" ", "").strip().upper()


def is_valid_isbn10(value):
    """يتحقق من ISBN-10 (رقم الفحص X مسموح في الخانة الأخيرة)."""
    isbn = clean(value)
    if len(isbn) != 10:
        return False
    total = 0
    for idx, ch in enumerate(isbn):
        if ch.isdigit():
            digit = int(ch)
        elif ch == "X" and idx == 9:
            digit = 10
        else:
            return False
        total += (10 - idx) * digit
    return total % 11 == 0


def is_valid_isbn13(value):
    """يتحقق من ISBN-13 بمعاملات 1/3."""
    isbn = clean(value)
    if len(isbn) != 13 or not isbn.isdigit():
        return False
    total = 0
    for idx, ch in enumerate(isbn):
        digit = int(ch)
        total += digit if idx % 2 == 0 else digit * 3
    return total % 10 == 0


def is_valid(value):
    """يتحقق تلقائيًا حسب الطول (10 أو 13)."""
    isbn = clean(value)
    if len(isbn) == 10:
        return is_valid_isbn10(isbn)
    if len(isbn) == 13:
        return is_valid_isbn13(isbn)
    return False


def isbn10_to_isbn13(value):
    """يحوّل ISBN-10 صالح إلى ISBN-13 ببادئة 978 وإعادة حساب الفحص."""
    isbn = clean(value)
    if not is_valid_isbn10(isbn):
        raise ValueError("invalid isbn-10")
    core = "978" + isbn[:9]
    total = 0
    for idx, ch in enumerate(core):
        digit = int(ch)
        total += digit if idx % 2 == 0 else digit * 3
    check = (10 - total % 10) % 10
    return core + str(check)


def isbn13_to_isbn10(value):
    """يحوّل ISBN-13 صالح (بادئة 978 فقط) إلى ISBN-10."""
    isbn = clean(value)
    if not is_valid_isbn13(isbn) or not isbn.startswith("978"):
        raise ValueError("invalid isbn-13 or unsupported prefix")
    core = isbn[3:12]
    total = sum((10 - idx) * int(ch) for idx, ch in enumerate(core))
    check = (11 - total % 11) % 11
    if check == 10:
        check = "X"
    return core + str(check)


def isbn13_check_digit(core12):
    """يحسب رقم فحص ISBN-13 لأول 12 خانة."""
    core = clean(core12)
    if len(core) != 12 or not core.isdigit():
        raise ValueError("expected 12 digits")
    total = 0
    for idx, ch in enumerate(core):
        digit = int(ch)
        total += digit if idx % 2 == 0 else digit * 3
    return str((10 - total % 10) % 10)


def format_isbn13(value, sep="-"):
    """ينسّق ISBN-13 بمجموعات: 978-3-16-148410-0 تقريبًا."""
    isbn = clean(value)
    if len(isbn) != 13:
        raise ValueError("expected 13 digits")
    return sep.join([isbn[0:3], isbn[3:4], isbn[4:9], isbn[9:12], isbn[12:]])


__all__ = [
    "clean", "is_valid_isbn10", "is_valid_isbn13", "is_valid",
    "isbn10_to_isbn13", "isbn13_to_isbn10", "isbn13_check_digit", "format_isbn13",
]
