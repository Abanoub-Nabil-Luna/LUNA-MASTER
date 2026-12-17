"""اختبارات luna_result_type — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_result_type import (
    Err,
    Ok,
    attempt,
    collect,
    first_ok,
    partition,
    sequence_dict,
)


def test_ok_basics():
    r = Ok(5)
    assert r.is_ok() is True
    assert r.is_err() is False
    assert r.unwrap() == 5
    assert r.unwrap_or(0) == 5


def test_err_basics():
    r = Err("فشل")
    assert r.is_ok() is False
    assert r.is_err() is True
    assert r.unwrap_or("بديل") == "بديل"


def test_err_unwrap_raises():
    try:
        Err("x").unwrap()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ok_map():
    assert Ok(2).map(lambda v: v * 10) == Ok(20)


def test_err_map_noop():
    assert Err("e").map(lambda v: v * 10) == Err("e")


def test_map_err_transforms():
    assert Err(404).map_err(lambda c: "كود " + str(c)) == Err("كود 404")


def test_ok_map_err_noop():
    assert Ok(1).map_err(lambda e: e) == Ok(1)


def test_and_then_chaining():
    result = Ok(3).and_then(lambda v: Ok(v * 2)).and_then(lambda v: Ok(v + 1))
    assert result == Ok(7)


def test_and_then_short_circuits():
    result = Err("توقف").and_then(lambda v: Ok(v))
    assert result == Err("توقف")


def test_or_else_recovers():
    recovered = Err("ناقص").or_else(lambda e: Ok("افتراضي:" + str(e)))
    assert recovered == Ok("افتراضي:ناقص")


def test_attempt_success():
    assert attempt(lambda a, b: a + b, 2, 3) == Ok(5)


def test_attempt_failure():
    result = attempt(lambda: 1 / 0)
    assert result.is_err() is True
    assert "division" in result.error or "صفر" in result.error or result.error


def test_collect_all_ok():
    assert collect([Ok(1), Ok(2)]) == Ok([1, 2])


def test_collect_first_err():
    assert collect([Ok(1), Err("bad"), Ok(3)]) == Err("bad")


def test_partition():
    oks, errs = partition([Ok(1), Err("a"), Ok(2), Err("b")])
    assert oks == [Ok(1), Ok(2)]
    assert errs == [Err("a"), Err("b")]


def test_sequence_dict():
    got = sequence_dict({"a": Ok(1), "b": Ok(2)})
    assert got == Ok({"a": 1, "b": 2})
    assert sequence_dict({"a": Err("x")}) == Err("x")


def test_first_ok():
    assert first_ok([Err("1"), Ok(9), Ok(5)]) == Ok(9)
    assert first_ok([Err("1"), Err("2")]) == Err("2")
    assert first_ok([]).is_err() is True


def test_equality():
    assert Ok(1) == Ok(1)
    assert Ok(1) != Ok(2)
    assert Err("x") == Err("x")
    assert Ok(1) != Err(1)
