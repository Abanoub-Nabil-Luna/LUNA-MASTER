"""اختبارات luna_json_lines — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_json_lines import (
    chunk_records,
    count_records,
    dumps,
    extract_field,
    filter_records,
    is_valid,
    loads,
    loads_strict,
    merge_streams,
    parse_line,
    project,
)


def test_dumps_and_loads_roundtrip():
    records = [{"اسم": "أحمد", "عمر": 30}, {"اسم": "ليلى", "عمر": 25}]
    text = dumps(records)
    got, errors = loads(text)
    assert got == records
    assert errors == []


def test_dumps_trailing_newline():
    assert dumps([{"a": 1}]).endswith("\n")
    assert dumps([]) == ""


def test_parse_line():
    assert parse_line('{"x": 1}') == {"x": 1}
    try:
        parse_line("{bad")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_loads_skips_bad_lines():
    text = '{"a": 1}\nnot-json\n{"b": 2}\n'
    records, errors = loads(text)
    assert records == [{"a": 1}, {"b": 2}]
    assert len(errors) == 1
    assert errors[0]["line"] == 2


def test_loads_strict_raises():
    try:
        loads_strict('{"a": 1}\nbroken\n')
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_loads_ignores_blank_lines():
    records, _e = loads('\n\n{"a": 1}\n\n')
    assert records == [{"a": 1}]


def test_filter_records():
    text = '{"n": 1}\n{"n": 5}\n{"n": 3}\n'
    got = filter_records(text, lambda r: r["n"] > 2)
    assert got == [{"n": 5}, {"n": 3}]


def test_project():
    records = [{"a": 1, "b": 2, "c": 3}]
    assert project(records, ["a", "c"]) == [{"a": 1, "c": 3}]
    assert project(records, ["z"]) == [{}]
    assert project(records, ["z"], keep_missing=True) == [{"z": None}]


def test_merge_streams():
    a = dumps([{"i": 1}])
    b = dumps([{"i": 2}, {"i": 3}])
    merged = merge_streams(a, b)
    got, _e = loads(merged)
    assert got == [{"i": 1}, {"i": 2}, {"i": 3}]


def test_count_records():
    assert count_records('{"a":1}\n{"b":2}\nbad\n') == 2


def test_is_valid():
    assert is_valid('{"a":1}\n{"b":2}') is True
    assert is_valid('{"a":1}\nbad') is False


def test_extract_field():
    text = '{"v": 10}\n{"v": 20}\n{"other": 1}\n'
    assert extract_field(text, "v", default=0) == [10, 20, 0]


def test_chunk_records():
    chunks = chunk_records([{"i": i} for i in range(5)], 2)
    assert len(chunks) == 3
    first, _e = loads(chunks[0])
    assert first == [{"i": 0}, {"i": 1}]


def test_chunk_bad_size():
    try:
        chunk_records([{"a": 1}], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
