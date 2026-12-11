# -*- coding: utf-8 -*-
"""Capability: CAP-speaker_recognition (تمييز المتحدثين).

تسجيل بصمات صوتية محلية للأسماء (enrollment) ثم تمييز المتحدث لاحقًا من متجه
تضمين (embedding) — لتخصيص الردود («أهلًا يا أبونوب») لا كبوابة أمنية أبدًا.
مطوَّرة على أقوى الأساس المفتوح: resemblyzer (Apache-2.0) — متجهات d-vector
بعد 256 واجهة برمجة بسيطة، وهو الأساس المستخدم في أعمال Servolab البحثية
المشهورة. بديل محلي بنفس الواجهة: pyannote embedding (MIT) الموجود أصلًا
لميزة ملاحظات الاجتماعات.

قاعدة الصدق في هذا المحرك:
- البصمة الصوتية (متجه أرقام) تبقى على الجهاز في ملف JSON محلي — لا شبكة ولا
  سحابة في أي مسار، ولا يخرج أي مقطع صوتي من الجهاز أبدًا.
- التسجيل يحتاج موافقة صريحة (consent=True) — البصمة الصوتية بيانات حساسة،
  والرفض حالة واضحة لا التفاف.
- الحذف مدعوم بالكامل: remove(name) يمسح البصمة نهائيًا من الملف.
- التمييز تلميح تخصيص مساعد فقط: ليس تحقق هوية أمنيًا ولا دليل إثبات — الصوت
  يمكن تقليده، فلا تُبنى عليه صلاحيات أو قرارات حساسة.
- بدون التبعية الاختيارية أو المتجهات: حالة unavailable_needs_setup — لا تمييز
  وهمي ولا مطابقة ملفّقة.

الإعداد الموثق (مرة واحدة):
1) python -m pip install resemblyzer (قسم الصوت في requirements-optional.txt)
2) سجّل 3 عينات صوتية على الأقل لكل اسم (5 ثوانٍ أو أكثر لكل عينة، بلا ضوضاء).
3) اختياري: LUNA_SPEAKER_THRESHOLD (افتراضي 0.72).
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

FEATURE_ID = "CAP-speaker_recognition"
FEATURE_NAME = "تمييز المتحدثين"

SETUP_GUIDE = [
    "1) python -m pip install resemblyzer (قسم الصوت في requirements-optional.txt).",
    "2) سجّل 3 عينات صوتية على الأقل لكل اسم (5 ثوانٍ أو أكثر لكل عينة).",
    "3) اختياري: LUNA_SPEAKER_THRESHOLD لضبط حساسية المطابقة (افتراضي 0.72).",
]

STATE_NEEDS_SETUP = "unavailable_needs_setup"
STATE_MATCH = "speaker_matched"
STATE_UNKNOWN = "speaker_unknown"
STATE_CONSENT_REQUIRED = "error_consent_required"

DEFAULT_THRESHOLD = 0.72
MIN_ENROLL_SAMPLES = 3


def cosine_similarity(a, b) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    na = math.sqrt(sum(float(x) * float(x) for x in a))
    nb = math.sqrt(sum(float(y) * float(y) for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def normalize_embedding(vector) -> list[float]:
    values = [float(x) for x in (vector or [])]
    if not values:
        return []
    norm = math.sqrt(sum(x * x for x in values))
    if norm == 0.0:
        return values
    return [x / norm for x in values]


def average_embedding(vectors) -> list[float]:
    clean = [list(map(float, v)) for v in (vectors or []) if list(v)]
    if not clean:
        return []
    dim = len(clean[0])
    if any(len(v) != dim for v in clean):
        raise ValueError("أبعاد المتجهات غير متطابقة.")
    avg = [sum(v[i] for v in clean) / len(clean) for i in range(dim)]
    return normalize_embedding(avg)


class SpeakerProfileStore:
    """مخزن بصمات محلي (JSON على الجهاز) — المسار محقون والتشغيل كله محلي."""

    def __init__(self, root_path) -> None:
        self.root = Path(root_path)
        self.file = self.root / "speaker_profiles.json"

    def load(self) -> dict:
        if not self.file.is_file():
            return {}
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def save(self, profiles: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.file.write_text(
            json.dumps(profiles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class SpeakerIdentifier:
    """تسجيل وتمييز محلي بالكامل: embedder محقون + مخزن محلي + قرارات صادقة."""

    def __init__(self, embedder_loader, store: SpeakerProfileStore | None = None,
                 threshold: float = DEFAULT_THRESHOLD, min_samples: int = MIN_ENROLL_SAMPLES) -> None:
        self.embedder_loader = embedder_loader
        self.store = store
        self.threshold = float(threshold)
        self.min_samples = int(min_samples)

    def deps_available(self) -> bool:
        try:
            return self.embedder_loader() is not None
        except Exception:
            return False

    def _store(self) -> SpeakerProfileStore:
        if self.store is None:
            self.store = SpeakerProfileStore(Path.home() / ".luna" / "speaker_profiles")
        return self.store

    def enroll(self, name: str, embeddings, consent: bool = False) -> dict:
        if not consent:
            return {"state": STATE_CONSENT_REQUIRED,
                    "reason_ar": "تسجيل بصمة صوتية يحتاج موافقة صريحة — البصمة بيانات حساسة تبقى على جهازك."}
        label = str(name or "").strip()
        if not label or len(label) > 60:
            return {"state": "error_invalid_name",
                    "reason_ar": "الاسم مطلوب (حتى 60 حرفًا)."}
        vectors = [list(map(float, v)) for v in (embeddings or []) if list(v)]
        if len(vectors) < self.min_samples:
            return {"state": "error_not_enough_samples",
                    "reason_ar": f"يلزم {self.min_samples} عينات على الأقل — وصلت {len(vectors)} فقط.",
                    "required": self.min_samples, "received": len(vectors)}
        try:
            embedding = average_embedding(vectors)
        except ValueError:
            return {"state": "error_dimension_mismatch",
                    "reason_ar": "أبعاد التضمينات غير متطابقة — كل العينات من نفس المُضمِّن."}
        if not embedding:
            return {"state": "error_invalid_embedding",
                    "reason_ar": "التضمينات فارغة أو غير صالحة."}
        store = self._store()
        profiles = store.load()
        existed = label in profiles
        profiles[label] = {
            "embedding": [round(x, 6) for x in embedding],
            "samples": (profiles[label]["samples"] if existed else 0) + len(vectors),
            "dimension": len(embedding),
        }
        store.save(profiles)
        return {"state": "enrolled", "name": label, "updated_existing": existed,
                "total_samples": profiles[label]["samples"], "dimension": len(embedding),
                "note_ar": "البصمة محفوظة على جهازك فقط، ويمكن حذفها في أي وقت."}

    def identify(self, embedding) -> dict:
        if not self.deps_available():
            return {"state": STATE_NEEDS_SETUP, "setup_guide": SETUP_GUIDE,
                    "reason_ar": "resemblyzer غير مُثبَّت — التثبيت اختياري والمعالجة محلية."}
        vector = [float(x) for x in (embedding or [])]
        if not vector:
            return {"state": "error_invalid_embedding",
                    "reason_ar": "لا يوجد تضمين صالح للمقارنة."}
        best_name, best_score = None, -1.0
        for name, profile in self._store().load().items():
            stored = profile.get("embedding") or []
            score = cosine_similarity(vector, stored)
            if score > best_score:
                best_name, best_score = name, score
        if best_name is not None and best_score >= self.threshold:
            return {"state": STATE_MATCH, "match": best_name,
                    "similarity": round(best_score, 4), "threshold": self.threshold,
                    "note_ar": "تلميح تخصيص فقط — ليس تحقق هوية أمنيًا."}
        return {"state": STATE_UNKNOWN, "match": None,
                "similarity": round(max(best_score, 0.0), 4), "threshold": self.threshold,
                "note_ar": "لم أعرف المتحدث — يمكن تسجيل بصمته من هنا."}

    def verify(self, name: str, embedding) -> dict:
        label = str(name or "").strip()
        profile = self._store().load().get(label)
        if not profile:
            return {"state": STATE_UNKNOWN, "verified": False,
                    "reason_ar": f"لا توجد بصمة مسجّلة للاسم: {label}"}
        vector = [float(x) for x in (embedding or [])]
        score = cosine_similarity(vector, profile.get("embedding") or [])
        return {"state": STATE_MATCH if score >= self.threshold else STATE_UNKNOWN,
                "verified": score >= self.threshold, "name": label,
                "similarity": round(score, 4), "threshold": self.threshold}

    def remove(self, name: str) -> dict:
        label = str(name or "").strip()
        store = self._store()
        profiles = store.load()
        if label not in profiles:
            return {"state": "error_not_found", "reason_ar": f"لا توجد بصمة للاسم: {label}"}
        del profiles[label]
        store.save(profiles)
        return {"state": "removed", "name": label,
                "note_ar": "حُذفت البصمة نهائيًا من ملفك المحلي."}

    def list_profiles(self) -> dict:
        return {
            name: {"samples": info.get("samples", 0), "dimension": info.get("dimension", 0)}
            for name, info in sorted(self._store().load().items())
        }


def build_identifier_from_env(store: SpeakerProfileStore | None = None) -> SpeakerIdentifier:
    def loader():
        import resemblyzer  # noqa: F401
        return resemblyzer
    return SpeakerIdentifier(
        loader,
        store=store,
        threshold=float(os.environ.get("LUNA_SPEAKER_THRESHOLD", str(DEFAULT_THRESHOLD)) or DEFAULT_THRESHOLD),
    )
