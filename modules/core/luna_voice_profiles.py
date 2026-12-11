"""Canonical Egyptian VoiceTuT speaker catalogue and safe settings migration."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any

VOICE_OPTIONS = (
    ("Ahmed", "أحمد"), ("Ali", "علي"), ("Hassan", "حسن"),
    ("Karim", "كريم"), ("Mahmoud", "محمود"), ("Mohammed", "محمد"),
    ("Mostafa", "مصطفى"), ("Ramy", "رامي"), ("Shaker", "شاكر"),
    ("Tareq", "طارق"), ("Yehia", "يحيى"), ("Youssef", "يوسف"),
    ("Hadeer", "هدير"), ("Hanan", "حنان"), ("Mariam", "مريم"),
    ("Rana", "رنا"), ("Sarah", "سارة"), ("Yasmin", "ياسمين"),
    ("Yara", "يارا"),
)
VOICE_IDS = frozenset(item[0] for item in VOICE_OPTIONS)
VOICE_LABELS = dict(VOICE_OPTIONS)
DEFAULT_VOICE = "Yasmin"
DEFAULT_PODCAST_VOICES = {"host": "Ahmed", "expert": "Yasmin"}
_LEGACY_EDGE_IDS = frozenset({"ar-EG-SalmaNeural", "ar-EG-ShakirNeural"})
_LEGACY_LABELS = frozenset({"سلمى", "بودي", "salma", "shakirneural", "salma neural"})


def speaker_id_from_name(value: Any) -> str | None:
    text = str(value or "").strip()
    if text in VOICE_IDS:
        return text
    normalized = text.casefold()
    for speaker_id, label in VOICE_OPTIONS:
        if normalized in {speaker_id.casefold(), label.casefold()}:
            return speaker_id
    return None


def speaker_label(value: Any) -> str:
    speaker_id = speaker_id_from_name(value)
    return VOICE_LABELS.get(speaker_id, speaker_id or "")


def sanitize_voice_state(state: dict) -> bool:
    """Remove retired Edge voice IDs from settings, saved profiles and podcast roles."""
    if not isinstance(state, dict):
        return False
    changed = False
    if state.get("voice_name") not in VOICE_IDS:
        state["voice_name"] = DEFAULT_VOICE
        changed = True
    profiles = state.get("voice_profiles")
    if isinstance(profiles, dict):
        kept = {}
        for name, profile in profiles.items():
            if not isinstance(profile, dict):
                changed = True
                continue
            speaker = profile.get("voice", profile.get("speaker"))
            if speaker not in VOICE_IDS:
                changed = True
                continue
            normalized = dict(profile)
            normalized["voice"] = speaker
            normalized.pop("speaker", None)
            kept[str(name)[:40]] = normalized
        if kept != profiles:
            state["voice_profiles"] = kept
            changed = True
    elif profiles is not None:
        state["voice_profiles"] = {}
        changed = True
    podcast = state.get("podcast_voices")
    if not isinstance(podcast, dict):
        podcast = {}
    normalized_podcast = {
        role: podcast.get(role) if podcast.get(role) in VOICE_IDS else default
        for role, default in DEFAULT_PODCAST_VOICES.items()
    }
    if podcast != normalized_podcast:
        state["podcast_voices"] = normalized_podcast
        changed = True
    if state.get("tts_backend") != "voicetut":
        state["tts_backend"] = "voicetut"
        changed = True
    return changed


def voicetut_checkpoint_status(model_path: str | Path | None = None) -> dict[str, Any]:
    """Inspect local model files only. This function never downloads model weights."""
    configured = str(model_path or os.getenv("LOKY_VOICETUT_MODEL_PATH", "")).strip().strip('"')
    if not configured:
        return {"ready": False, "path": "", "reason": "نموذج VoiceTuT المصري غير موجود محليًا. لم يتم تنزيله تلقائيًا."}
    root = Path(configured).expanduser()
    references = root / "reference_speakers" / "references.json"
    has_weights = any((root / name).is_file() for name in ("model.safetensors", "pytorch_model.bin", "model.pt"))
    if not root.is_dir() or not references.is_file() or not has_weights:
        return {"ready": False, "path": str(root), "reason": "checkpoint غير مكتمل؛ يلزم ملف أوزان وreference_speakers/references.json."}
    try:
        runtime_missing = [
            name for name in ("torch", "voicetut_tts")
            if importlib.util.find_spec(name) is None
        ]
    except (ImportError, ValueError):
        runtime_missing = ["torch/voicetut_tts"]
    if runtime_missing:
        return {
            "ready": False,
            "path": str(root),
            "reason": "الأوزان موجودة، لكن متطلبات تشغيل VoiceTuT غير مكتملة. ثبّت PyTorch المتوافق ثم requirements-voicetut.txt.",
        }
    return {"ready": True, "path": str(root), "reason": "حزمة VoiceTuT المحلية جاهزة."}
