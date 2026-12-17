"""اختبارات luna_blob_store — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_blob_store import (
    BlobStore,
    dedupe_list,
    short_digest,
    unique_contents,
    verify,
)


def test_put_and_get():
    store = BlobStore()
    digest = store.put(b"hello")
    assert store.get(digest) == b"hello"
    assert store.count() == 1


def test_put_str_encodes():
    store = BlobStore()
    digest = store.put("مرحبا")
    assert store.get(digest) == "مرحبا".encode("utf-8")


def test_dedupe():
    store = BlobStore()
    d1 = store.put(b"same")
    d2 = store.put(b"same")
    assert d1 == d2
    assert store.count() == 1
    assert store.total_bytes() == 4


def test_get_invalid_digest():
    store = BlobStore()
    for bad in ["", "zz", "abc"]:
        try:
            store.get(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_get_missing():
    store = BlobStore()
    missing = "0" * 64
    assert store.get(missing, default="d") == "d"


def test_has_and_delete():
    store = BlobStore()
    digest = store.put(b"x")
    assert store.has(digest) is True
    assert store.delete(digest) is True
    assert store.has(digest) is False
    assert store.delete(digest) is False


def test_size():
    store = BlobStore()
    digest = store.put(b"12345")
    assert store.size(digest) == 5


def test_list_all_and_clear():
    store = BlobStore()
    store.put(b"a")
    store.put(b"b")
    assert len(store.list_all()) == 2
    store.clear()
    assert store.count() == 0


def test_digest_of():
    store = BlobStore()
    assert store.digest_of(b"a") == store.put(b"a")


def test_dedupe_list():
    out = dedupe_list([b"a", b"a", b"b", "a"])
    assert out[0] == out[1]
    assert out[0] == out[3]
    assert out[2] != out[0]


def test_unique_contents():
    out = unique_contents(["x", "x", "y", b"x"])
    assert out == ["x", "y"] or len(out) == 3 and out.count("x") == 2


def test_verify():
    store = BlobStore()
    digest = store.put(b"data")
    assert verify(b"data", digest) is True
    assert verify(b"other", digest) is False
    assert verify("data", digest) is True


def test_short_digest():
    assert short_digest("a" * 64, 8) == "aaaaaaaa"
    try:
        short_digest("abc", 8)
        assert False, "expected ValueError"
    except ValueError:
        pass
