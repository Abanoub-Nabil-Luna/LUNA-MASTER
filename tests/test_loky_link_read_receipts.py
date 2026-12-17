# -*- coding: utf-8 -*-
"""اختبارات إيصالات القراءة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_read_receipts import ReadReceipts, ReadReceiptsError


def test_mark_and_read():
    r = ReadReceipts()
    assert r.mark_read("m1", "u1", 100) is True
    assert r.mark_read("m1", "u1", 150) is True  # تحديث زمن
    assert r.read_by("m1", "u1") is True
    assert r.read_at("m1", "u1") == 150
    assert r.read_by("m1", "u2") is False
    assert r.reader_count("m1") == 1
    assert r.reader_count("ghost") == 0


def test_first_reader():
    r = ReadReceipts()
    r.mark_read("m1", "u2", 300)
    r.mark_read("m1", "u1", 100)
    r.mark_read("m1", "u3", 200)
    assert r.first_reader("m1") == "u1"  # الأصغر زمنًا
    assert r.first_reader("ghost") is None
    # ترتيب الإدراج للقراء
    assert set(r.readers("m1")) == {"u2", "u1", "u3"}


def test_validation():
    r = ReadReceipts()
    with pytest.raises(ReadReceiptsError):
        r.mark_read("", "u1", 1)
    with pytest.raises(ReadReceiptsError):
        r.mark_read("m1", "", 1)
    with pytest.raises(ReadReceiptsError):
        r.mark_read("x" * 65, "u1", 1)
    with pytest.raises(ReadReceiptsError):
        r.mark_read("m1", "y" * 65, 1)


def test_all_read_and_cap():
    r = ReadReceipts()
    r.mark_read("a", "u1", 1)
    r.mark_read("b", "u1", 2)
    assert r.all_read(["a", "b"]) is True
    assert r.all_read(["a", "c"]) is False
    assert r.all_read([]) is True
    r2 = ReadReceipts()
    for i in range(50):
        r2.mark_read("m", "u" + str(i), i)
    with pytest.raises(ReadReceiptsError):
        r2.mark_read("m", "u50", 50)
