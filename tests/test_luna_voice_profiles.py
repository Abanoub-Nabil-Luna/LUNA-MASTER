from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_voice_profiles import (
    DEFAULT_PODCAST_VOICES, DEFAULT_VOICE, VOICE_IDS, VOICE_OPTIONS,
    speaker_id_from_name, speaker_label, sanitize_voice_state, voicetut_checkpoint_status,
)


def test_catalog_contains_nineteen_egyptian_speakers_and_arabic_labels():
    assert len(VOICE_OPTIONS) == len(VOICE_IDS) == 19
    assert speaker_id_from_name("ياسمين") == "Yasmin"
    assert speaker_label("Yasmin") == "ياسمين"
    assert speaker_id_from_name("Ahmed") == "Ahmed"


def test_retired_edge_speaker_settings_are_removed_and_migrated():
    state = {
        "voice_name": "ar-EG-SalmaNeural",
        "voice_rate": "-10%",
        "voice_profiles": {
            "old female": {"voice": "ar-EG-SalmaNeural", "rate": "-5%"},
            "old male": {"voice": "ar-EG-ShakirNeural", "rate": "+0%"},
            "Egyptian Yasmin": {"voice": "Yasmin", "rate": "-5%"},
        },
        "podcast_voices": {"host": "ar-EG-ShakirNeural", "expert": "ar-EG-SalmaNeural"},
    }
    assert sanitize_voice_state(state) is True
    assert state["voice_name"] == DEFAULT_VOICE
    assert state["voice_rate"] == "-10%"
    assert state["voice_profiles"] == {"Egyptian Yasmin": {"voice": "Yasmin", "rate": "-5%"}}
    assert state["podcast_voices"] == DEFAULT_PODCAST_VOICES
    assert state["tts_backend"] == "voicetut"


def test_valid_voice_settings_are_preserved_without_change():
    state = {
        "voice_name": "Hanan", "voice_rate": "+10%",
        "voice_profiles": {"main": {"voice": "Hanan", "rate": "+10%"}},
        "podcast_voices": {"host": "Ahmed", "expert": "Yasmin"},
        "tts_backend": "voicetut",
    }
    assert sanitize_voice_state(state) is False
    assert state["voice_name"] == "Hanan"


def test_retired_and_unknown_speakers_are_not_selectable():
    assert speaker_id_from_name("بودي") is None
    assert speaker_id_from_name("سلمى") is None
    assert speaker_id_from_name("ar-EG-ShakirNeural") is None
    assert speaker_id_from_name("NotARealVoice") is None


def test_checkpoint_status_never_downloads_and_requires_local_manifest(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_VOICETUT_MODEL_PATH", raising=False)
    assert voicetut_checkpoint_status()["ready"] is False
    root = tmp_path / "voicetut"
    root.mkdir()
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_PATH", str(root))
    assert voicetut_checkpoint_status()["ready"] is False
    (root / "model.safetensors").write_bytes(b"weights")
    (root / "reference_speakers").mkdir()
    (root / "reference_speakers" / "references.json").write_text("[]", encoding="utf-8")
    import luna_voice_profiles
    monkeypatch.setattr(luna_voice_profiles.importlib.util, "find_spec", lambda _name: object())
    assert voicetut_checkpoint_status()["ready"] is True



def test_legacy_edge_voice_ids_are_only_kept_as_migration_markers():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    desktop_requirements = (ROOT / "requirements-desktop.txt").read_text(encoding="utf-8")
    assert "ar-EG-SalmaNeural" not in main_source
    assert "ar-EG-ShakirNeural" not in main_source
    assert "بودي" not in main_source and "سلمى" not in main_source
    assert "import edge_tts" not in main_source
    assert "edge-tts" not in requirements
    assert "edge-tts" not in desktop_requirements



def test_voice_settings_do_not_store_audio_samples_or_enable_automatic_memory():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    profile_source = (ROOT / "modules" / "core" / "core_voice" / "luna_voice_profiles.py").read_text(encoding="utf-8")
    assert "voice_name" in profile_source
    assert "voice_rate" in main_source
    assert "memory_auto_consent" in main_source
    assert "setChecked(bool(PARTIAL_FEATURES.state.get('memory_auto_consent', False)))" in main_source
    assert "MEMORY_PLUS.observe(message, source='chat')" in main_source
    # خيار الذاكرة لكل رسالة: الافتراضي يبقى إعداد المستخدم نفسه، والإلغاء للرسالة
    # الواحدة فقط ولا يحذف بيانات ولا يتجاوز الموافقات (composer_toggles).
    assert "_ComposerToggles.memory_enabled(" in main_source
    assert "PARTIAL_FEATURES.state.get('memory_auto_consent', False))" in main_source
    assert "persona_guidance(PARTIAL_FEATURES.state)" in main_source



def test_catalog_speaker_names_match_the_vendored_voice_tut_ui_registry():
    import re

    speaker_source = (
        ROOT / "third_party" / "VoiceTuT-TTS" / "voicetut_tts" / "speakers.py"
    ).read_text(encoding="utf-8")
    block = speaker_source.split("ARABIC_NAMES: Dict[str, str] = {", 1)[1].split("\n}", 1)[0]
    bundled = set(re.findall(r'"([A-Z][a-z]+)":', block))
    assert bundled == set(VOICE_IDS)


def test_checkpoint_status_requires_local_runtime_packages(tmp_path, monkeypatch):
    import luna_voice_profiles

    root = tmp_path / "core_voice"
    (root / "reference_speakers").mkdir(parents=True)
    (root / "model.safetensors").write_bytes(b"weights")
    (root / "reference_speakers" / "references.json").write_text("[]", encoding="utf-8")
    monkeypatch.setenv("LOKY_VOICETUT_MODEL_PATH", str(root))
    monkeypatch.setattr(luna_voice_profiles.importlib.util, "find_spec", lambda _name: None)
    status = voicetut_checkpoint_status()
    assert status["ready"] is False
    assert "PyTorch" in status["reason"]
