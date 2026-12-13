"""اختبارات Personality Engine — ملف هوية دائم مستقل عن الموديل."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "modules"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from modules.core.ui_support.luna_personality_engine import (  # noqa: E402
    MAX_FACTS,
    MAX_PHRASES,
    PersonalityEngine,
)


@pytest.fixture
def engine(tmp_path):
    return PersonalityEngine(tmp_path / "state" / "luna_personality.json",
                             persona_state={"persona": {"humor": 70}})


def test_identity_defaults_persist_across_reload(engine, tmp_path):
    assert engine.identity["name"] == "لونا"
    engine.set_identity("name", "نور")
    reloaded = PersonalityEngine(tmp_path / "state" / "luna_personality.json")
    assert reloaded.identity["name"] == "نور"


def test_signature_phrases_bounded_and_deduped(engine):
    engine.add_signature_phrase("تحت أمرك.")
    engine.add_signature_phrase("تحت أمرك.")
    assert engine.signature_phrases() == ["تحت أمرك."]
    with pytest.raises(ValueError):
        for i in range(MAX_PHRASES + 1):
            engine.add_signature_phrase(f"عبارة رقم {i}")
    assert len(engine.signature_phrases()) == MAX_PHRASES


def test_remove_signature_phrase_validates_index(engine):
    engine.add_signature_phrase("واحد")
    with pytest.raises(ValueError):
        engine.remove_signature_phrase(5)
    assert engine.remove_signature_phrase(1) == "واحد"
    assert engine.signature_phrases() == []


def test_bind_memory_facts_dedups_and_bounds(engine):
    facts = [f"حقيقة {i}" for i in range(MAX_FACTS + 5)]
    added = engine.bind_memory_facts(facts)
    assert added == MAX_FACTS
    assert engine.bind_memory_facts(facts) == 0
    assert len(engine.memory_facts()) == MAX_FACTS


def test_unbind_clears_facts(engine):
    engine.bind_memory_facts(["أحب البرمجة"])
    assert engine.unbind_memory_facts() == 1
    assert engine.memory_facts() == []


def test_system_prompt_block_is_model_independent(engine):
    engine.set_identity("creator_note", "المنشئ صاحب المشروع")
    engine.add_signature_phrase("تحت أمرك.")
    engine.bind_memory_facts(["المستخدم مطوّر"])
    block = engine.system_prompt_block()
    assert "مستقل عن الموديل" in block
    assert "لونا" in block
    assert "تحت أمرك." in block
    assert "المستخدم مطوّر" in block
    assert len(block) <= 2000


def test_traits_come_from_persona_sliders(engine):
    traits = engine.traits()
    assert traits["humor"] == 70
    assert set(traits) == {"humor", "bluntness", "detail", "formality"}


def test_handle_command_show_and_set_name(engine):
    reply, changed = engine.handle_command("هويتك")
    assert changed is False
    assert "ملف هوية LUNA" in reply
    reply, changed = engine.handle_command("هويتك اسم سارة")
    assert changed is True
    assert engine.identity["name"] == "سارة"
    assert engine.handle_command("أهلاً") is None


def test_handle_command_phrase_add_remove_and_errors(engine):
    reply, changed = engine.handle_command("هويتك عبارة تحت أمرك")
    assert changed is True
    assert "تحت أمرك" in reply
    reply, _ = engine.handle_command("هويتك شيل عبارة 9")
    assert "غير موجود" in reply
    reply, changed = engine.handle_command("هويتك شيل عبارة 1")
    assert changed is True
    assert engine.signature_phrases() == []


def test_handle_command_bind_and_unbind(engine):
    reply, changed = engine.handle_command(
        "هويتك اربط الذاكرة", facts_getter=lambda: ["المستخدم مهندس"]
    )
    assert changed is True
    assert engine.memory_facts() == ["المستخدم مهندس"]
    reply, changed = engine.handle_command("هويتك فك الربط")
    assert changed is True
    assert engine.memory_facts() == []


def test_corrupt_state_file_falls_back_to_defaults(tmp_path):
    path = tmp_path / "luna_personality.json"
    path.write_text("{invalid json", encoding="utf-8")
    engine = PersonalityEngine(path)
    assert engine.identity["name"] == "لونا"
    assert engine.signature_phrases() == []
    reply, _ = engine.handle_command("هويتك اسم نور")
    assert "نور" in reply
    assert json.loads(path.read_text(encoding="utf-8"))["identity"]["name"] == "نور"


def test_commands_reject_control_characters_and_trim(engine):
    engine.handle_command("هويتك اسم   نو ر   ")
    assert engine.identity["name"] == "نو ر"
