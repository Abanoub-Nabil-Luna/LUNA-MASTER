# -*- coding: utf-8 -*-
"""مختبر الذكاء الإبداعي (النظام 33): توليد بستراتيجيات متنوعة وسجل صادق.

يثبت أن التوليد المحلي حتمي ومتنوع فعلًا، وأن أي استدعاء نموذج يُحصى
بصدق (model_calls/model_errors)، وأن السجل يُخزَّن ويُفلتر ويُقرَّر
بدقة — بلا شبكة وبلا موديل في أي اختبار.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_creative_intelligence import (  # noqa: E402
    FEATURE_ID,
    STRATEGIES,
    IdeaLab,
)


def test_feature_identity():
    assert FEATURE_ID == "LOKY-033"
    assert len(STRATEGIES) == 6


def test_generate_without_generator_is_local_and_diverse(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    result = lab.generate("تطبيق مراجعة للطلاب")
    assert result["model_calls"] == 0 and result["model_errors"] == 0
    assert result["count"] == len(STRATEGIES) * 2
    assert {idea["strategy"] for idea in result["ideas"]} == set(STRATEGIES)
    for idea in result["ideas"]:
        assert idea["source"] == "local"
        assert idea["topic"] == "تطبيق مراجعة للطلاب"
        assert idea["status"] == "raw"
        assert "تطبيق مراجعة للطلاب" in idea["text"]


def test_generate_is_deterministic_without_a_model(tmp_path):
    first = IdeaLab(tmp_path / "a.json").generate("موضوع")
    second = IdeaLab(tmp_path / "b.json").generate("موضوع")
    assert [i["text"] for i in first["ideas"]] == [i["text"] for i in second["ideas"]]


def test_generate_with_injected_generator_counts_calls_honestly(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")

    def generator(prompt):
        assert "استراتيجية" in prompt
        return ["فكرة من النموذج"]

    result = lab.generate("موضوع", per_strategy=1, generator=generator)
    assert result["model_calls"] == len(STRATEGIES)
    assert result["model_errors"] == 0
    assert all(idea["source"] == "model" for idea in result["ideas"])
    assert lab.stats()["ideas_from_model"] == len(STRATEGIES)


def test_generator_failure_falls_back_to_local_and_is_declared(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")

    def broken(prompt):
        raise RuntimeError("model down")

    result = lab.generate("موضوع", generator=broken)
    assert result["model_calls"] == len(STRATEGIES)
    assert result["model_errors"] == len(STRATEGIES)
    assert all(idea["source"] == "local" for idea in result["ideas"])


def test_generate_validates_topic_strategy_and_count(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    with pytest.raises(ValueError):
        lab.generate("   ")
    with pytest.raises(ValueError):
        lab.generate("م" * 201)
    with pytest.raises(ValueError):
        lab.generate("موضوع", per_strategy=0)
    with pytest.raises(ValueError):
        lab.generate("موضوع", per_strategy=11)
    with pytest.raises(ValueError):
        lab.generate("موضوع", strategies=["not_a_strategy"])


def test_ideas_persist_and_filters_are_exact(tmp_path):
    path = tmp_path / "ideas.json"
    lab = IdeaLab(path)
    lab.generate("موضوع أول")
    lab.generate("موضوع ثان", strategies=["inversion"], per_strategy=1)

    assert len(IdeaLab(path).list_ideas(topic="موضوع أول")) == 12
    assert [i["strategy"] for i in IdeaLab(path).list_ideas(topic="موضوع ثان")] == ["inversion"]
    assert all(i["status"] == "raw" for i in IdeaLab(path).list_ideas(status="raw"))
    with pytest.raises(ValueError):
        IdeaLab(path).list_ideas(strategy="nope")
    with pytest.raises(ValueError):
        IdeaLab(path).list_ideas(status="nope")


def test_decide_updates_status_and_validates(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    lab.generate("موضوع", strategies=["scaling"], per_strategy=2)
    idea_id = lab.list_ideas()[0]["id"]

    updated = lab.decide(idea_id, "selected")
    assert updated["status"] == "selected"
    assert [i["id"] for i in lab.list_ideas(status="selected")] == [idea_id]
    assert lab.stats()["selected"] == 1

    assert lab.decide(9999, "selected") is None
    with pytest.raises(ValueError):
        lab.decide(idea_id, "maybe")


def test_record_manual_idea_continues_ids_and_validates(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    lab.generate("موضوع", strategies=["inversion"], per_strategy=1)
    manual = lab.record("موضوع", "combination", "فكرة يدوية من المستخدم")
    assert manual["id"] == 2 and manual["source"] == "manual"
    with pytest.raises(ValueError):
        lab.record("موضوع", "not_a_strategy", "نص")
    with pytest.raises(ValueError):
        lab.record("موضوع", "combination", "   ")
    with pytest.raises(ValueError):
        lab.record("موضوع", "combination", "نص", source="alien")


def test_corrupt_store_fails_closed_without_overwriting_original(tmp_path):
    path = tmp_path / "ideas.json"
    original = "ليس json أصلًا"
    path.write_text(original, encoding="utf-8")
    lab = IdeaLab(path)
    with pytest.raises(ValueError, match="تالف"):
        lab.list_ideas()
    assert path.read_text(encoding="utf-8") == original


def test_store_has_bounded_idea_count(tmp_path):
    from features.loky_creative_intelligence import MAX_STORED_IDEAS

    path = tmp_path / "ideas.json"
    path.write_text(
        __import__("json").dumps({
            "next_id": 1,
            "ideas": [
                {"id": i + 1, "topic": "موضوع", "strategy": "inversion",
                 "text": "فكرة", "status": "raw", "source": "local",
                 "created_at": "2026-12-15T00:00:00+00:00"}
                for i in range(MAX_STORED_IDEAS)
            ]
        }),
        encoding="utf-8",
    )
    lab = IdeaLab(path)
    with pytest.raises(ValueError, match="حد سجل"):
        lab.record("موضوع", "inversion", "فكرة جديدة")


def test_model_generator_string_is_not_treated_as_character_list(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    result = lab.generate("موضوع", strategies=["inversion"], generator=lambda prompt: "هذه ليست قائمة")
    assert result["model_calls"] == 1
    assert result["model_errors"] == 1
    assert all(item["source"] == "local" for item in result["ideas"])


def test_duplicate_strategies_are_rejected(tmp_path):
    lab = IdeaLab(tmp_path / "ideas.json")
    with pytest.raises(ValueError, match="مرة واحدة"):
        lab.generate("موضوع", strategies=["inversion", "inversion"])


def test_invalid_idea_record_fails_closed_without_dropping_records(tmp_path):
    import json
    path = tmp_path / "ideas.json"
    original = {
        "next_id": 2,
        "ideas": [{
            "id": 1, "topic": "موضوع", "strategy": "invalid",
            "text": "فكرة", "status": "raw", "source": "local",
            "created_at": "2026-12-15T00:00:00+00:00",
        }],
    }
    path.write_text(json.dumps(original, ensure_ascii=False), encoding="utf-8")
    lab = IdeaLab(path)
    with pytest.raises(ValueError, match="غير صالح"):
        lab.list_ideas()
    assert json.loads(path.read_text(encoding="utf-8")) == original
