# -*- coding: utf-8 -*-
"""اختبارات نموذج لوحة الاسترجاع — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_retrieval_panel_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_retrieval_panel_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def hit(doc="d1", chunk="c1", text="نص", score=0.9, source="book"):
    return {"doc_id": doc, "chunk_id": chunk, "text": text, "score": score, "source": source}


def test_confidence_boundaries(mod):
    assert mod.confidence_label(1.0) == "عالية"
    assert mod.confidence_label(0.75) == "عالية"
    assert mod.confidence_label(0.74) == "متوسطة"
    assert mod.confidence_label(0.45) == "متوسطة"
    assert mod.confidence_label(0.44) == "منخفضة"
    assert mod.confidence_label(0.0) == "منخفضة"


def test_rows_sorted_by_score_then_ids(mod):
    report = mod.build_panel_rows([
        hit(doc="b", chunk="c", score=0.9),
        hit(doc="a", chunk="c", score=0.9),
        hit(doc="z", chunk="c", score=0.5),
    ])
    assert [(row.doc_id, row.score) for row in report["rows"]] == [("a", 0.9), ("b", 0.9), ("z", 0.5)]
    assert report["kept"] == 3 and report["dropped"] == 0


def test_clip_on_word_boundary(mod):
    long_text = "كلمة " * 100
    row = mod.build_panel_rows([hit(text=long_text)])["rows"][0]
    assert len(row.display_text) <= mod.MAX_TEXT_LENGTH + 1
    assert row.display_text.endswith("…")
    without_ellipsis = row.display_text[:-1]
    assert not without_ellipsis.endswith(" ")


def test_short_text_untouched(mod):
    row = mod.build_panel_rows([hit(text="سطر قصير")])["rows"][0]
    assert row.display_text == "سطر قصير"


def test_whitespace_normalized(mod):
    row = mod.build_panel_rows([hit(text="  نص   مبعثر   هنا  ")])["rows"][0]
    assert row.display_text == "نص مبعثر هنا"


def test_rejections_counted_not_crashing(mod):
    report = mod.build_panel_rows([
        "خيط",
        hit(doc="", chunk="c"),
        hit(doc="d", chunk=""),
        hit(doc="d", chunk="c", score=2.0),
        hit(doc="d", chunk="c", score="عالي"),
        hit(doc="d", chunk="c", text="   "),
        hit(doc="d", chunk="c", score=-0.1),
        hit(),
    ])
    assert report["kept"] == 1
    assert report["dropped"] == 7
    assert any("ليس خريطة" in r for r in report["rejected"])
    assert any("درجة خارج" in r for r in report["rejected"])
    assert any("نص فارغ" in r for r in report["rejected"])
    assert any("دون الحد" in r for r in report["rejected"])


def test_min_score_filter(mod):
    report = mod.build_panel_rows([hit(score=0.3), hit(doc="d2", chunk="c2", score=0.8)], min_score=0.5)
    assert report["kept"] == 1 and report["rows"][0].score == 0.8


def test_min_score_validated(mod):
    with pytest.raises(mod.PanelError):
        mod.build_panel_rows([hit()], min_score=1.5)
    with pytest.raises(mod.PanelError):
        mod.build_panel_rows([hit()], min_score=-0.5)


def test_source_defaults_and_confidence_present(mod):
    row = mod.build_panel_rows([hit(source="", score=0.6)])["rows"][0]
    assert row.source == "مجهول" and row.confidence == "متوسطة"
    assert set(row.to_dict()) == {"doc_id", "chunk_id", "display_text", "score", "source", "confidence"}
