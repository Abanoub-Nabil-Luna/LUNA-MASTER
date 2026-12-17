"""اختبارات luna_fixed_width — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fixed_width import (
    define_fields,
    format_report,
    pack_record,
    pack_table,
    pad_line,
    total_width,
    unpack_record,
    unpack_table,
    unpack_tuple,
    validate_line,
)

FIELDS = define_fields(("id", 5, "right"), ("name", 10), ("city", 8))


def test_define_and_width():
    assert total_width(FIELDS) == 23
    assert FIELDS[0] == {"name": "id", "width": 5, "align": "right"}


def test_define_invalid_width():
    try:
        define_fields(("bad", 0))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_define_invalid_align():
    try:
        define_fields(("bad", 3, "center"))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_pack_record_alignment():
    line = pack_record(FIELDS, ["42", "أحمد", "القاهرة"])
    assert len(line) == 23
    assert line[0:5] == "   42"
    assert "أحمد" in line
    assert "القاهرة" in line


def test_pack_truncates_long_values():
    line = pack_record(FIELDS, ["123456", "name-too-long-here", "x"])
    assert len(line) == 23
    assert line[0:5] == "12345"


def test_pack_wrong_count_raises():
    try:
        pack_record(FIELDS, ["1", "2"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unpack_record_round_trip():
    line = pack_record(FIELDS, ["7", "sara", "alex"])
    record = unpack_record(FIELDS, line)
    assert record == {"id": "7", "name": "sara", "city": "alex"}


def test_unpack_tuple():
    line = pack_record(FIELDS, ["9", "omar", "giza"])
    assert unpack_tuple(FIELDS, line) == ["9", "omar", "giza"]


def test_unpack_short_line():
    record = unpack_record(FIELDS, "1")
    assert record["id"] == "1"
    assert record["name"] == ""


def test_table_round_trip():
    rows = [["1", "أ", "ك"], ["2", "ب", "ل"]]
    text = pack_table(FIELDS, rows, header=True)
    records = unpack_table(FIELDS, text, skip_header=True)
    assert len(records) == 2
    assert records[0]["id"] == "1"
    assert records[1]["name"] == "ب"


def test_validate_line():
    ok, length = validate_line(FIELDS, pack_record(FIELDS, ["", "", ""]))
    assert ok is True
    assert length == 23
    ok2, _ = validate_line(FIELDS, "short")
    assert ok2 is False


def test_pad_line():
    assert len(pad_line(FIELDS, "abc")) == 23
    assert len(pad_line(FIELDS, "x" * 40)) == 23


def test_format_report():
    report = format_report(FIELDS, [["1", "أحمد", "ق"], ["2", "سارة", "ل"]], title="التقرير")
    lines = report.splitlines()
    assert lines[0] == "التقرير"
    assert lines[2].startswith("---")
    assert "أحمد" in lines[3]
