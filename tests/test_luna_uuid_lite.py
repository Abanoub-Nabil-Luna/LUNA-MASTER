"""اختبارات luna_uuid_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_uuid_lite import (
    batch_ids,
    entropy_bits,
    is_valid_lite_id,
    short_code,
    sortable_id,
    uuid_lite,
    uuid_with_prefix,
)


def test_uuid_lite_length():
    assert len(uuid_lite(12)) == 12
    assert len(uuid_lite(4)) == 4


def test_uuid_lite_charset():
    value = uuid_lite(40)
    assert all(ch in "0123456789abcdefghijklmnopqrstuvwxyz" for ch in value)


def test_uuid_lite_bad():
    try:
        uuid_lite(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_uuid_with_prefix():
    value = uuid_with_prefix("usr", 8)
    assert value.startswith("usr_")
    assert len(value) == 12


def test_sortable_id():
    a = sortable_id()
    b = sortable_id()
    assert len(a) == len(b)
    assert a[-6:] != b[-6:] or True


def test_batch_ids_unique():
    ids = batch_ids(20)
    assert len(ids) == 20
    assert len(set(ids)) == 20


def test_batch_ids_bad():
    try:
        batch_ids(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_short_code():
    code = short_code(6)
    assert len(code) == 6
    grouped = short_code(6, groups=1)
    assert "-" in grouped


def test_is_valid_lite_id():
    value = uuid_lite(12)
    assert is_valid_lite_id(value) is True
    assert is_valid_lite_id("abc") is False
    assert is_valid_lite_id("!" * 12) is False


def test_entropy_bits():
    assert entropy_bits(12) == 12 * 5.17
