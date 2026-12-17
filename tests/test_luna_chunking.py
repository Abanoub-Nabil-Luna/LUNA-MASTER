"""اختبارات luna_chunking — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_chunking import (
    batch_iter,
    chunk,
    chunk_by_weights,
    chunk_exact,
    chunk_text,
    interleave,
    rolling_pairs,
    split_at,
    window,
)


def test_chunk_basic():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([], 3) == []
    assert chunk([1], 5) == [[1]]


def test_chunk_bad_size():
    for bad in [0, -2]:
        try:
            chunk([1], bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_chunk_exact_even():
    assert chunk_exact([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_chunk_exact_uneven():
    out = chunk_exact([1, 2, 3, 4, 5], 2)
    assert out == [[1, 2, 3], [4, 5]]
    assert chunk_exact([1, 2], 5) == [[1], [2], [], [], []]


def test_chunk_exact_bad_parts():
    try:
        chunk_exact([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_chunk_by_weights():
    out = chunk_by_weights([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 1])
    assert [len(p) for p in out] == [5, 5]
    assert out[0] + out[1] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]


def test_chunk_by_weights_bad():
    try:
        chunk_by_weights([1, 2], [0, 1])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_chunk_text_plain():
    assert chunk_text("abcdef", 2) == ["ab", "cd", "ef"]


def test_chunk_text_words():
    out = chunk_text("hello world foo bar", 11, preserve_words=True)
    assert all(len(p) <= 11 for p in out)
    assert " ".join(out) == "hello world foo bar"


def test_window():
    assert window([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]
    assert window([1, 2, 3, 4], 2, step=2) == [[1, 2], [3, 4]]
    assert window([1], 3) == []


def test_window_bad_args():
    try:
        window([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rolling_pairs():
    assert rolling_pairs([1, 2, 3]) == [(1, 2), (2, 3)]
    assert rolling_pairs([]) == []


def test_split_at():
    text = "a-b-c"
    out = split_at(text, lambda ch: ch == "-")
    assert out == ["a", "-b", "-c"]


def test_interleave():
    assert interleave([1, 2, 3], ["a", "b"]) == [1, "a", 2, "b", 3]


def test_batch_iter():
    got = list(batch_iter(range(5), 2))
    assert got == [[0, 1], [2, 3], [4]]
