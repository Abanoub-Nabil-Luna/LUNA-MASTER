# -*- coding: utf-8 -*-
"""اختبارات مفلطح CSV — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_csv_flattener.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_csv_flattener", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_basic_parse_with_conversion(mod):
    parsed = mod.parse_csv("name,age,score\nأحمد,30,91.5\nسارة,25,")
    assert parsed["header"] == ["name", "age", "score"]
    assert parsed["rows"][0] == {"name": "أحمد", "age": 30, "score": 91.5}
    assert parsed["rows"][1]["score"] is None
    assert parsed["count"] == 2


def test_quoted_field_with_delimiter_and_quotes(mod):
    text = 'name,note\n"سالم، أبو خالد","قال ""مرحبًا"" بصوت عالٍ"'
    parsed = mod.parse_csv(text)
    row = parsed["rows"][0]
    assert row["name"] == "سالم، أبو خالد"
    assert row["note"] == 'قال "مرحبًا" بصوت عالٍ'


def test_custom_delimiter(mod):
    parsed = mod.parse_csv("أ|ب\n1|2", delimiter="|")
    assert parsed["header"] == ["أ", "ب"] and parsed["rows"][0] == {"أ": 1, "ب": 2}


def test_ragged_rows_rejected(mod):
    with pytest.raises(mod.CsvError):
        mod.parse_csv("أ,ب\n1")
    with pytest.raises(mod.CsvError):
        mod.parse_csv("أ,ب\n1,2,3")


def test_unclosed_quote_rejected(mod):
    with pytest.raises(mod.CsvError):
        mod.parse_csv('name,note\n"غير مغلق,2')


def test_delimiter_validation(mod):
    for bad in ("", ",,", "\n", "\r"):
        with pytest.raises(mod.CsvError):
            mod.parse_csv("أ,ب", delimiter=bad)
    with pytest.raises(mod.CsvError):
        mod.parse_csv("أ,ب", quote="''")
    with pytest.raises(mod.CsvError):
        mod.parse_csv("أ,ب", delimiter=",", quote=",")


def test_empty_and_whitespace_input(mod):
    with pytest.raises(mod.CsvError):
        mod.parse_csv("")
    with pytest.raises(mod.CsvError):
        mod.parse_csv("   ")


def test_crlf_handled(mod):
    parsed = mod.parse_csv("أ,ب\r\n1,2\r\n")
    assert parsed["rows"] == [{"أ": 1, "ب": 2}]


def test_to_rows_order(mod):
    rows = mod.to_rows("أ,ب\n1,2\n3,4")
    assert rows == [[1, 2], [3, 4]]


def test_column_values(mod):
    values = mod.column_values("name,age\nأ,30\nب,25", "age")
    assert values == [30, 25]
    with pytest.raises(mod.CsvError):
        mod.column_values("name,age\nأ,30", "ghost")


def test_no_eval_injection(mod):
    parsed = mod.parse_csv("code\n__import__('os')\n2+2")
    assert parsed["rows"][0]["code"] == "__import__('os')"
    assert parsed["rows"][1]["code"] == "2+2"


def test_row_limit(mod):
    big = "أ\n" + "\n".join(str(i) for i in range(mod.MAX_ROWS + 1))
    with pytest.raises(mod.CsvError):
        mod.parse_csv(big)
