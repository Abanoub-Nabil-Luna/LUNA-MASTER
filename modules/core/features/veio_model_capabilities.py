# -*- coding: utf-8 -*-
"""سجل القدرات على مستوى النموذج (المرحلة 13) — فوق سجل المزودين الموجود بلا استبداله.

الفجوة (أمر التنفيذ — المرحلة 13): القدرات كانت على مستوى المزود فقط
(`RuntimeCapabilities`)، فكل نماذج المزود تُفترض متساوية. هذا السجل يجيب عن
«ماذا يفعل هذا النموذج تحديدًا» بثلاثة مستويات إثبات صادقة:

- `verified_protocol_adapter`: ينفذه محول البروتوكول في ModelRouter فعليًا
  (سلوك الكود الموجود، لا افتراض).
- `documented_by_provider`: فارق مُسجَّل لهذا النموذج تحديدًا من توثيق مزوده —
  غير مُتحقق منه على هذا الجهاز.
- `inherited_provider_default`: لا يوجد سجل خاص بالنموذج — القدرة موروثة من
  محول المزود، وقد تختلف عن النموذج الفعلي؛ يُعرض ذلك بصدق.

القاعدة: القدرة غير المدعومة لا تُعرض مفعلة أبدًا، وسجل المزودين الحالي يظل
المصدر الأعلى — هذا السجل قراءة منه ولا يغيّره.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from modules.core.providers.provider_registry import (
    PROVIDER_REGISTRY,
    RuntimeCapabilities,
    normalize_provider,
)

EVIDENCE_ADAPTER = "verified_protocol_adapter"
EVIDENCE_DOCUMENTED = "documented_by_provider"
EVIDENCE_INHERITED = "inherited_provider_default"

_CAPABILITY_FIELDS = tuple(RuntimeCapabilities().__dict__)


@dataclass(frozen=True)
class ModelCapabilityRecord:
    """فارق موثق لنموذج واحد تحديدًا — المفاتيح الغائبة تُورَّث من المزود."""

    provider_id: str
    model: str
    capabilities: dict[str, bool] = field(default_factory=dict)
    context_window: int | None = None
    evidence: str = EVIDENCE_DOCUMENTED
    note: str = ""


_MODEL_RECORDS: tuple[ModelCapabilityRecord, ...] = (
    ModelCapabilityRecord(
        provider_id="groq",
        model="openai/gpt-oss-20b",
        capabilities={"structured_output": False, "native_tool_calls": False},
        context_window=131072,
        note="Groq يرفض استدعاء الأدوات الأصلي بلا tools (tool_use_failed) — الـRouter يتعامل معه بمسار نصي بديل، فلا يُعلن الأدوات الأصلية متاحة.",
    ),
    ModelCapabilityRecord(
        provider_id="ollama",
        model="llama3.2",
        capabilities={"image_input": False, "audio_input": False},
        note="النموذج النصي المحلي الافتراضي — الوسائط تتطلب نماذج رؤية منفصلة لا تُفعَّل تلقائيًا.",
    ),
    ModelCapabilityRecord(
        provider_id="deepseek",
        model="deepseek-flash",
        capabilities={
            "image_input": True,
            "native_tool_calls": True,
            "streaming": True,
            "structured_output": True,
        },
        context_window=1_048_576,
        evidence=EVIDENCE_ADAPTER,
        note=(
            "DeepSeek Flash هو الموديل الحالي متعدد الوسائط؛ يعلن /models النص والصورة. "
            "الأدوات في non-thinking mode عبر ToolAgent، وJSON-object mode والبث النصي "
            "موصولان في محول VEIO."
        ),
    ),
    ModelCapabilityRecord(
        provider_id="deepseek",
        model="deepseek-v4-pro",
        capabilities={
            "image_input": False,
            "native_tool_calls": True,
            "streaming": True,
            "structured_output": True,
        },
        context_window=1_048_576,
        evidence=EVIDENCE_DOCUMENTED,
        note=(
            "DeepSeek V4 Pro موديل نصي بحسب قائمة /models الحالية؛ لا يرث دعم الصور "
            "من Flash. السياق والقدرات المعلنة تحتاج فحصًا حيًا بمفتاح الحساب."
        ),
    ),
)

_RECORDS_BY_KEY = {
    (record.provider_id, record.model.strip().casefold()): record
    for record in _MODEL_RECORDS
}


def _provider_defaults(provider_id: str) -> dict[str, Any]:
    definition = PROVIDER_REGISTRY[provider_id]
    caps = definition.capabilities
    return {name: bool(getattr(caps, name)) for name in _CAPABILITY_FIELDS}


def capabilities_for(provider: str, model: str | None = None) -> dict[str, Any]:
    """قدرات (مزود، نموذج) بمستوى إثبات صادق — بلا ادعاء غير متحقق منه."""
    provider_id = normalize_provider(provider)
    model_text = str(model or "").strip()
    model_id = model_text or str(PROVIDER_REGISTRY[provider_id].default_model or "").strip()
    defaults = _provider_defaults(provider_id)
    record = _RECORDS_BY_KEY.get((provider_id, model_id.casefold()))
    if record is None:
        return {
            "provider_id": provider_id,
            "model": model_id,
            "capabilities": defaults,
            "context_window": None,
            "evidence": EVIDENCE_INHERITED,
            "note": "لا يوجد سجل خاص بهذا النموذج — القدرات موروثة من محول المزود وقد تختلف فعليًا؛ لم تُتحقق على هذا الجهاز.",
        }
    resolved = dict(defaults)
    resolved.update({k: bool(v) for k, v in record.capabilities.items()})
    return {
        "provider_id": provider_id,
        "model": model_id,
        "capabilities": resolved,
        "context_window": record.context_window,
        "evidence": record.evidence,
        "note": record.note,
    }


def supports(provider: str, model: str | None, capability: str) -> bool:
    """هل تُعلن هذه القدرة متاحة لهذا النموذج؟ القدرة المجهولة = لا."""
    if capability not in _CAPABILITY_FIELDS:
        return False
    return bool(capabilities_for(provider, model)["capabilities"].get(capability, False))


def capability_note(provider: str, model: str | None = None) -> str:
    """سطر عربي مختصر للواجهة — يفرق بين المتحقق والمفترض."""
    info = capabilities_for(provider, model)
    caps = info["capabilities"]
    active = [name for name in _CAPABILITY_FIELDS if caps.get(name)]
    inactive = [name for name in _CAPABILITY_FIELDS if not caps.get(name)]
    labels = {
        "text_chat": "نص",
        "streaming": "بث",
        "native_tool_calls": "أدوات أصلية",
        "structured_output": "مخرجات مهيكلة",
        "image_input": "صور",
        "audio_input": "صوت داخل",
        "audio_output": "صوت خارج",
        "video_input": "فيديو",
    }
    parts = [f"{labels[name]}: {'✓' if caps.get(name) else '✗'}" for name in _CAPABILITY_FIELDS]
    if info["evidence"] == EVIDENCE_INHERITED:
        head = "افتراض موروث من محول المزود"
    elif info["evidence"] == EVIDENCE_DOCUMENTED:
        head = "موثق من المزود (غير مُتحقق على هذا الجهاز)"
    else:
        head = "متحقق من محول البروتوكول"
    text = f"{info['model']} — {head} | " + " · ".join(parts)
    if info["context_window"]:
        text += f" | سياق: {info['context_window']:,}"
    return text


def capability_report() -> list[dict[str, Any]]:
    """تقرير قراءة فقط لكل مزود ونموذجه الافتراضي — لإعدادات VEIO."""
    rows = []
    for provider_id, definition in PROVIDER_REGISTRY.items():
        info = capabilities_for(provider_id, definition.default_model)
        rows.append({
            "provider_id": provider_id,
            "label": definition.label,
            "model": info["model"],
            "evidence": info["evidence"],
            "context_window": info["context_window"],
            "capabilities": dict(info["capabilities"]),
            "unsupported": [name for name, on in info["capabilities"].items() if not on],
            "note": info["note"],
        })
    return rows


__all__ = [
    "ModelCapabilityRecord", "capabilities_for", "supports", "capability_note",
    "capability_report", "EVIDENCE_ADAPTER", "EVIDENCE_DOCUMENTED", "EVIDENCE_INHERITED",
]
