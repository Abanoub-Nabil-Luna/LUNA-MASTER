# -*- coding: utf-8 -*-
"""اختبارات ملف شخصية LUNA الموحد (المرحلة 6 — بند 12).

تغطي: التحقق الصارم، الحفظ الذري والتحميل fail-closed، منح الذاكرة
المصرَّح به، وقواعد الاحتفاظ الموحدة، والتكامل مع وحدات المشروع القائمة.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from luna_persona_profile import (
    DEFAULT_RETENTION,
    MEMORY_KINDS,
    PersonaProfileError,
    PersonaProfile,
    build_avatar_persona_profile,
    from_components,
    load,
    save,
    validate,
)
from luna_voice_profiles import VOICE_IDS
from loky_persona import DEFAULT as DEFAULT_SLIDERS


class TestValidation:
    def test_default_components_profile_is_valid(self):
        profile = from_components()
        assert validate(profile.to_dict()) == []

    def test_unknown_voice_speaker_rejected(self):
        with pytest.raises(PersonaProfileError, match="voice_speaker"):
            from_components(voice_speaker="Robot-X")

    def test_every_voice_tut_speaker_accepted(self):
        for speaker in sorted(VOICE_IDS):
            assert from_components(voice_speaker=speaker).voice_speaker == speaker

    def test_sliders_clamped_from_persona_state_shape(self):
        state = {"persona": {"humor": 250, "bluntness": -5}}
        profile = from_components(persona_state=state)
        assert profile.persona_sliders == {
            "humor": 100,
            "bluntness": 0,
            "detail": DEFAULT_SLIDERS["detail"],
            "formality": DEFAULT_SLIDERS["formality"],
        }

    def test_flat_slider_dict_also_accepted(self):
        profile = from_components(persona_state={"humor": 80})
        assert profile.persona_sliders["humor"] == 80

    def test_arabic_names_are_command_vocabulary_not_state(self):
        from loky_persona import NAMES

        assert NAMES["مرح"] == "humor"
        profile = from_components(persona_state={"persona": {"humor": 80}})
        assert profile.persona_sliders["humor"] == 80

    def test_memory_grants_must_be_known_kinds(self):
        with pytest.raises(PersonaProfileError, match="memory_grants"):
            from_components(memory_grants=("secret_files",))
        with pytest.raises(PersonaProfileError, match="memory_grants"):
            from_components(memory_grants=())

    def test_empty_name_and_bad_version_rejected(self):
        errors = validate({"name": "  ", "voice_speaker": "Yasmin", "memory_grants": ["preferences"]})
        assert any("name" in error for error in errors)
        errors2 = validate({"version": 99, "name": "لونا", "voice_speaker": "Yasmin", "memory_grants": ["preferences"]})
        assert any("version" in error for error in errors2)

    def test_non_object_profile_rejected(self):
        assert validate(["not", "an", "object"]) == ["profile: must be a JSON object."]


class TestPersistence:
    def test_save_load_roundtrip(self, tmp_path: Path):
        profile = from_components(
            voice_speaker="Ahmed",
            persona_state={"persona": {"humor": 70}},
            active_look={"model": "luna-glb", "hair": "default"},
            memory_grants=("preferences", "task_context"),
        )
        target = tmp_path / "persona" / "profile.json"
        assert save(profile, target) is True
        loaded = load(target)
        assert loaded == profile

    def test_save_is_atomic_and_leaves_no_tmp(self, tmp_path: Path):
        profile = from_components()
        target = tmp_path / "profile.json"
        save(profile, target)
        assert target.is_file()
        assert not target.with_suffix(".json.tmp").exists()
        assert json.loads(target.read_text(encoding="utf-8"))["name"] == "لونا"

    def test_load_missing_file_fails_closed(self, tmp_path: Path):
        with pytest.raises(PersonaProfileError, match="not found"):
            load(tmp_path / "missing.json")

    def test_load_corrupt_json_fails_closed(self, tmp_path: Path):
        target = tmp_path / "profile.json"
        target.write_text("{not json", encoding="utf-8")
        with pytest.raises(PersonaProfileError, match="unreadable"):
            load(target)

    def test_load_invalid_values_fails_closed(self, tmp_path: Path):
        target = tmp_path / "profile.json"
        target.write_text(
            json.dumps({"name": "لونا", "voice_speaker": "Robo", "memory_grants": ["preferences"]}),
            encoding="utf-8",
        )
        with pytest.raises(PersonaProfileError, match="voice_speaker"):
            load(target)


class TestMemoryGrantsAndLifecycle:
    def test_allowed_kinds_is_sorted_whitelist(self):
        profile = from_components(memory_grants=("task_context", "preferences"))
        assert profile.allowed_memory_kinds() == ("preferences", "task_context")

    def test_retention_rule_none_for_ungranted_kind(self):
        profile = from_components(memory_grants=("preferences",))
        assert profile.retention_rule("task_context") is None
        assert profile.retention_rule("preferences") == DEFAULT_RETENTION["preferences"]

    def test_unified_retention_rules_cover_all_kinds(self):
        profile = from_components(memory_grants=MEMORY_KINDS)
        for kind in MEMORY_KINDS:
            rule = profile.retention_rule(kind)
            assert rule == "until_deleted" or (rule.startswith("days:") and 1 <= int(rule[5:]) <= 365)

    def test_invalid_retention_rule_rejected(self):
        with pytest.raises(PersonaProfileError, match="retention"):
            from_components(retention={"preferences": "forever"})

    def test_custom_retention_days_range_enforced(self):
        with pytest.raises(PersonaProfileError, match="retention"):
            from_components(memory_grants=("task_context",), retention={"task_context": "days:400"})
        profile = from_components(memory_grants=("task_context",), retention={"task_context": "days:30"})
        assert profile.retention_rule("task_context") == "days:30"

    def test_memory_tag_is_stable_and_limited_to_grants(self):
        profile = from_components(memory_grants=("corrections",))
        tag = profile.memory_tag()
        assert tag == {
            "persona_name": "لونا",
            "persona_version": 1,
            "grants": ("corrections",),
        }
        assert profile.memory_tag() == tag


class TestIntegrationWithExistingModules:
    def test_persona_state_from_loky_persona_state_shape(self):
        profile = from_components(persona_state={"persona": {"detail": 90}})
        assert profile.persona_sliders["detail"] == 90

    def test_to_dict_is_json_serializable(self):
        profile = from_components(memory_grants=MEMORY_KINDS)
        payload = json.dumps(profile.to_dict(), ensure_ascii=False)
        assert "memory_grants" in payload

    def test_frozen_profile_cannot_be_mutated(self):
        profile = from_components()
        with pytest.raises(Exception):
            profile.name = "غير لونا"  # type: ignore[misc]

    def test_profile_is_dataclass_instance(self):
        assert isinstance(from_components(), PersonaProfile)


def test_avatar_persona_profile_uses_the_same_saved_slider_values():
    profile = build_avatar_persona_profile({
        "persona": {
            "humor": 100,
            "bluntness": 100,
            "detail": 100,
            "formality": 0,
        }
    })
    assert profile == {
        "expression": 1.16,
        "head": 1.12,
        "hands": 1.16,
    }


def test_avatar_persona_profile_accepts_validated_persona_profile():
    saved = from_components(
        persona_state={
            "persona": {
                "humor": 0,
                "bluntness": 0,
                "detail": 0,
                "formality": 100,
            }
        }
    )
    profile = build_avatar_persona_profile(saved)
    assert profile == {
        "expression": 0.70,
        "head": 0.76,
        "hands": 0.74,
    }


def test_avatar_persona_profile_clamps_corrupt_values_and_is_bounded():
    profile = build_avatar_persona_profile({
        "persona_sliders": {
            "humor": "invalid",
            "bluntness": 1000,
            "detail": -20,
            "formality": None,
        }
    })
    assert all(0.65 <= value <= 1.2 for value in profile.values())
    assert set(profile) == {"expression", "head", "hands"}
