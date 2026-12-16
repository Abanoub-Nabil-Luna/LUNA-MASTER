# -*- coding: utf-8 -*-
"""ملف شخصية LUNA الموحد — مصدر الحقيقة الواحد لهويتها وقواعد ذاكرتها.

يحقق المتبقي من بند 12 في [خارطة الأفاتار](LUNA_AVATAR_MASTER_ROADMAP_AR.md):
- **ملف شخصية واضح:** هوية واحدة تجمع الاسم، الصوت المصري المعتمد
  (معرّف صالح من ``luna_voice_profiles``)، منزلقات الطباع الأربعة
  (بنفس دلالات ``loky_persona``)، والهيئة البصرية النشطة (فكّات
  ``luna_avatar_identity``).
- **ربط الذاكرة بمصرَّح فقط:** ``memory_grants`` قائمة بيضاء صريحة بأنواع
  المعلومات التي يُسمح للذاكرة بحفظها — أي نوع غير مدرج غير مصرَّح به.
- **قواعد lifecycle موحدة:** جدول احتفاظ واحد لكل نوع ذاكرة
  (``until_deleted`` أو ``days:N``) تستطيع مخازن الذاكرة الاستعلام عنه
  بدل قواعد متفرقة.
- الحفظ ذري بنفس نمط tmp+replace المعتمد في المشروع، والتحميل
  fail-closed: ملف فاسد أو غير صالح يُرفض ويُذكر السبب — لا استيراد صامت.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from luna_voice_profiles import VOICE_IDS
from loky_persona import DEFAULT as DEFAULT_SLIDERS

PROFILE_VERSION = 1
PROFILE_NAME = "لونا"

# أنواع الذاكرة المعروفة — أي نوع آخر لا يُفهم ولا يُمنح صامتًا.
MEMORY_KINDS = ("preferences", "task_context", "corrections", "conversation_summary")

# قواعد الاحتفاظ الموحدة الافتراضية لكل نوع.
DEFAULT_RETENTION = {
    "preferences": "until_deleted",
    "task_context": "days:7",
    "corrections": "until_deleted",
    "conversation_summary": "days:14",
}

MAX_GRANTS = len(MEMORY_KINDS)


class PersonaProfileError(ValueError):
    pass


def _normalize_sliders(raw: object) -> dict[str, int]:
    source = raw.get("persona") if isinstance(raw, dict) and isinstance(raw.get("persona"), dict) else (raw if isinstance(raw, dict) else {})
    out: dict[str, int] = {}
    for key in DEFAULT_SLIDERS:
        try:
            out[key] = max(0, min(100, int(source.get(key, DEFAULT_SLIDERS[key]))))
        except (TypeError, ValueError):
            out[key] = DEFAULT_SLIDERS[key]
    return out


def _parse_retention(raw: object, errors: list[str]) -> dict[str, str]:
    source = raw if isinstance(raw, dict) else dict(DEFAULT_RETENTION)
    rules: dict[str, str] = {}
    for kind in MEMORY_KINDS:
        rule = str(source.get(kind, DEFAULT_RETENTION[kind])).strip()
        if rule == "until_deleted" or (rule.startswith("days:") and rule[5:].isdigit() and 1 <= int(rule[5:]) <= 365):
            rules[kind] = rule
        else:
            errors.append(f"retention.{kind}: rule must be 'until_deleted' or 'days:N' (1-365).")
    return rules


@dataclass(frozen=True)
class PersonaProfile:
    """ملف شخصية واحد صالح بالكامل — لا يُنشأ إلا عبر التحقق."""

    name: str = PROFILE_NAME
    voice_speaker: str = "Yasmin"
    persona_sliders: dict[str, int] = field(default_factory=dict)
    identity_look: dict[str, str] = field(default_factory=dict)
    memory_grants: frozenset[str] = frozenset({"preferences", "corrections"})
    retention: dict[str, str] = field(default_factory=dict)
    version: int = PROFILE_VERSION

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "voice_speaker": self.voice_speaker,
            "persona_sliders": dict(self.persona_sliders),
            "identity_look": dict(self.identity_look),
            "memory_grants": sorted(self.memory_grants),
            "retention": dict(self.retention),
        }

    def allowed_memory_kinds(self) -> tuple[str, ...]:
        """أنواع الذاكرة المصرَّح بها فقط — أساس الحفظ في مخازن الذاكرة."""
        return tuple(sorted(self.memory_grants))

    def retention_rule(self, kind: str) -> str | None:
        """القاعدة الموحدة لنوع ذاكرة؛ نوع غير مصرَّح به يُرجع None."""
        if kind not in self.memory_grants:
            return None
        return self.retention.get(kind, DEFAULT_RETENTION.get(kind, "until_deleted"))

    def memory_tag(self) -> dict[str, object]:
        """ختم تُحمله مدخلات الذاكرة لربطها بهذا الملف تحديدًا."""
        return {
            "persona_name": self.name,
            "persona_version": self.version,
            "grants": self.allowed_memory_kinds(),
        }


def validate(raw: object) -> list[str]:
    """أخطاء ملف الشخصية ككائن خام — قائمة فارغة تعني صالحًا."""
    errors: list[str] = []
    if not isinstance(raw, dict):
        return ["profile: must be a JSON object."]
    if int(raw.get("version", PROFILE_VERSION)) != PROFILE_VERSION:
        errors.append(f"version: only {PROFILE_VERSION} is supported.")
    name = str(raw.get("name", "")).strip()
    if not name or len(name) > 60:
        errors.append("name: must be a non-empty label of at most 60 characters.")
    if str(raw.get("voice_speaker", "")) not in VOICE_IDS:
        errors.append("voice_speaker: must be one of the VoiceTuT speaker ids " + ", ".join(sorted(VOICE_IDS)) + ".")
    sliders = raw.get("persona_sliders", {})
    if not isinstance(sliders, dict):
        errors.append("persona_sliders: must be an object.")
    else:
        for key, value in sliders.items():
            if key not in DEFAULT_SLIDERS:
                errors.append(f"persona_sliders.{key}: unknown slider.")
            elif not isinstance(value, int) or not 0 <= value <= 100:
                errors.append(f"persona_sliders.{key}: must be an integer 0-100.")
    look = raw.get("identity_look", {})
    if not isinstance(look, dict) or not all(isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in look.items()):
        errors.append("identity_look: must map slot names to non-empty labels.")
    grants = raw.get("memory_grants")
    if not isinstance(grants, list) or not grants or not all(isinstance(g, str) and g in MEMORY_KINDS for g in grants):
        errors.append("memory_grants: must be a non-empty list drawn from " + ", ".join(MEMORY_KINDS) + ".")
    _parse_retention(raw.get("retention"), errors)
    return errors


def from_components(
    *,
    name: str = PROFILE_NAME,
    voice_speaker: str = "Yasmin",
    persona_state: dict | None = None,
    active_look: dict[str, str] | None = None,
    memory_grants: object = ("preferences", "corrections"),
    retention: dict[str, str] | None = None,
) -> PersonaProfile:
    """ابنِ الملف من مخرجات الوحدات الموجودة (منزلقات/صوت/هيئة)."""
    sliders = _normalize_sliders(persona_state or {})
    grants = frozenset(memory_grants or ())
    errors = validate(
        {
            "name": name,
            "voice_speaker": voice_speaker,
            "persona_sliders": sliders,
            "identity_look": active_look or {},
            "memory_grants": sorted(grants),
            "retention": retention or {},
        }
    )
    if errors:
        raise PersonaProfileError("; ".join(errors))
    return PersonaProfile(
        name=name,
        voice_speaker=voice_speaker,
        persona_sliders=sliders,
        identity_look=dict(active_look or {}),
        memory_grants=grants,
        retention=_parse_retention(retention, []),
    )


def save(profile: PersonaProfile, path: str | Path) -> bool:
    """حفظ ذري (tmp + os.replace) بنفس نمط بقية المشروع."""
    target = Path(path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(
        json.dumps(profile.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(tmp, target)
    return True


def load(path: str | Path) -> PersonaProfile:
    """تحميل fail-closed: ملف غائب/فاسد/غير صالح يُرفض مع السبب."""
    target = Path(path).expanduser().resolve()
    if not target.is_file():
        raise PersonaProfileError(f"persona profile not found: {target}")
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise PersonaProfileError(f"persona profile unreadable: {exc}") from exc
    errors = validate(raw)
    if errors:
        raise PersonaProfileError("; ".join(errors))
    return PersonaProfile(
        name=str(raw.get("name", PROFILE_NAME)),
        voice_speaker=str(raw.get("voice_speaker", "Yasmin")),
        persona_sliders=_normalize_sliders(raw.get("persona_sliders")),
        identity_look=dict(raw.get("identity_look") or {}),
        memory_grants=frozenset(raw.get("memory_grants")),
        retention=_parse_retention(raw.get("retention"), []),
    )


def build_avatar_persona_profile(state: object) -> dict[str, float]:
    """Map explicit saved persona sliders to bounded avatar presentation strength.

    This is presentation-only: it does not infer emotion, alter response text,
    create memory, or change permissions. Both the live settings state and the
    validated PersonaProfile object are accepted.
    """
    if isinstance(state, PersonaProfile):
        raw = state.persona_sliders
    elif isinstance(state, dict):
        candidate = state.get("persona_sliders", state)
        raw = candidate if isinstance(candidate, dict) else {}
    else:
        raw = {}

    sliders = _normalize_sliders(raw)
    humor = sliders["humor"] / 100.0
    bluntness = sliders["bluntness"] / 100.0
    detail = sliders["detail"] / 100.0
    formality = sliders["formality"] / 100.0

    # A lighter, more humorous style warms expressions; formality tempers them.
    expression = 0.82 + 0.34 * humor - 0.12 * formality
    # Bluntness gives head cues more definition without changing their choice.
    head = 0.86 + 0.26 * bluntness - 0.10 * formality
    # Detail controls explanatory hand intensity; formality restrains flourish.
    hands = 0.82 + 0.34 * detail - 0.08 * formality

    return {
        "expression": round(max(0.65, min(1.2, expression)), 3),
        "head": round(max(0.65, min(1.2, head)), 3),
        "hands": round(max(0.65, min(1.2, hands)), 3),
    }


__all__ = [
    "MEMORY_KINDS",
    "DEFAULT_RETENTION",
    "PersonaProfile",
    "PersonaProfileError",
    "from_components",
    "load",
    "save",
    "validate",
    "build_avatar_persona_profile",
]
