"""اختبارات luna_toml_write — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_toml_write import dumps, get, loads, roundtrip_ok


def test_loads_scalars():
    data = loads('name = "luna"\nversion = 2\nratio = 0.5\nflag = true')
    assert data == {"name": "luna", "version": 2, "ratio": 0.5, "flag": True}


def test_loads_table():
    data = loads('[server]\nhost = "local"\nport = 80\n')
    assert data["server"] == {"host": "local", "port": 80}


def test_loads_comments_and_quotes():
    data = loads('# c\n[k]\na = "x # y"')
    assert data["k"]["a"] == "x # y"


def test_loads_bad_line():
    try:
        loads("nokey")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_loads_array():
    data = loads('tags = ["a", "b", 2]')
    assert data["tags"] == ["a", "b", 2]


def test_dumps_basic():
    out = dumps({"name": "luna", "count": 3, "ok": False})
    assert 'name = "luna"' in out
    assert "count = 3" in out
    assert "ok = false" in out


def test_dumps_tables():
    out = dumps({"top": 1, "s": {"a": 2}})
    assert out.index("top = 1") < out.index("[s]")


def test_dumps_sort_keys():
    out = dumps({"b": 1, "a": 2}, sort_keys=True)
    assert out.index("a = 2") < out.index("b = 1")


def test_dumps_rejects_nesting():
    try:
        dumps({"s": {"deep": {"x": 1}}})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roundtrip():
    text = 'a = 1\n[t]\nb = "two"\nc = true\n'
    assert roundtrip_ok(text) is True


def test_get_dotted():
    data = loads('[t]\nkey = "v"')
    assert get(data, "t.key") == "v"


def test_get_missing():
    try:
        get({"a": 1}, "a.b")
        assert False, "expected KeyError"
    except KeyError:
        pass


def test_quote_escape():
    data = {"s": {"v": 'قول "مقتبس"'}}
    out = dumps(data)
    assert loads(out)["s"]["v"] == 'قول "مقتبس"'
