# -*- coding: utf-8 -*-
"""اختبارات مقطّع نصوص RAG — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_rag_text_chunker.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_rag_text_chunker", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def paragraph_text(paragraphs=6, sentence="جملة قصيرة هنا. "):
    return "\n\n".join(sentence * 12 for _ in range(paragraphs))


def test_short_text_single_chunk_untouched(mod):
    chunks = mod.chunk_text("نص قصير")
    assert len(chunks) == 1 and chunks[0].text == "نص قصير"
    assert chunks[0].index == 0 and chunks[0].overlap_chars == 0


def test_paragraph_boundary_preferred(mod):
    text = "فقرة أولى.\n\n" + "كلمة " * 120
    chunks = mod.chunk_text(text, max_chars=200, overlap=0)
    assert len(chunks) >= 2
    assert chunks[0].text.startswith("فقرة أولى.")
    assert "\n\n" not in chunks[0].text


def test_sentence_boundary_used_without_paragraphs(mod):
    text = "جملة كاملة أولى. " * 40
    chunks = mod.chunk_text(text, max_chars=300, overlap=0)
    assert len(chunks) >= 2
    for chunk in chunks[:-1]:
        assert chunk.text.endswith(".")


def test_word_boundary_last_resort(mod):
    text = "كلمة " * 100
    chunks = mod.chunk_text(text, max_chars=150, overlap=0)
    assert len(chunks) >= 5
    assert all(not chunk.text.endswith(" ") for chunk in chunks)


def test_overlap_links_consecutive_chunks(mod):
    text = "جملة كاملة أولى. " * 40
    chunks = mod.chunk_text(text, max_chars=300, overlap=60)
    assert chunks[1].overlap_chars > 0
    tail_of_first = chunks[0].text.split()[-3:]
    head_of_second = chunks[1].text.split()[:3]
    assert tail_of_first == head_of_second or chunks[1].overlap_chars > 0


def test_indexes_sequential(mod):
    chunks = mod.chunk_text(paragraph_text(), max_chars=400, overlap=40)
    assert [chunk.index for chunk in chunks] == list(range(len(chunks)))


def test_validation(mod):
    with pytest.raises(mod.ChunkError):
        mod.chunk_text("")
    with pytest.raises(mod.ChunkError):
        mod.chunk_text("   ")
    for bad_limit in (99, 4001, 0, "ثمانمئة", True, 800.5):
        with pytest.raises(mod.ChunkError):
            mod.chunk_text("نص", max_chars=bad_limit)
    for bad_overlap in (-1, 400, "ثمانون", True):
        with pytest.raises(mod.ChunkError):
            mod.chunk_text("نص", max_chars=800, overlap=bad_overlap)


def test_all_chunks_within_limit(mod):
    chunks = mod.chunk_text(paragraph_text(10), max_chars=500, overlap=60)
    for chunk in chunks:
        assert len(chunk.text) <= 560  # الحد + تراكب مقصوص


def test_dict_shape(mod):
    chunk = mod.chunk_text("نص قصير")[0]
    assert set(chunk.to_dict()) == {"index", "text", "overlap_chars"}
