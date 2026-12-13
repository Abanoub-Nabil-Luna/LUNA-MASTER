"""LUNA Personality Engine — ملف هوية دائم مستقلاً عن الموديل.

يوسّع نظام المؤشرات في loky_persona (أسلوب فقط) بطبقة هوية محفوظة:
الاسم، ملاحظة المنشئ، عبارات مميزة، وذكريات مصرح بها مستوردة من ذاكرة
الحقائق في main. أي موديل أو مزود يعمل داخل VEIO يقرأ نفس ملف الهوية،
فلا تتغير شخصية LUNA بتغيير النموذج.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from modules.core.ui_support.loky_persona import LABELS, persona_values

IDENTITY_DEFAULTS = {"name": "لونا", "product": "VEIO", "creator_note": ""}
MAX_NAME = 40
MAX_NOTE = 200
MAX_PHRASES = 8
MAX_PHRASE = 120
MAX_FACTS = 24
MAX_FACT = 200
MAX_BLOCK = 2000
STATE_VERSION = 1

_CMD_SHOW = re.compile(r"^(?:هويتك|هويتج|من انت|مين انت)\s*$")
_CMD_NAME = re.compile(r"^(?:هويتك|هويتج)\s+اسم\s+(.+)$")
_CMD_NOTE = re.compile(r"^(?:هويتك|هويتج)\s+(?:عن\s+)?منشئك\s+(.+)$")
_CMD_PHRASE = re.compile(r"^(?:هويتك|هويتج)\s+عبارة\s+(.+)$")
_CMD_DROP_PHRASE = re.compile(r"^(?:هويتك|هويتج)\s+شيل\s+عبارة\s+(\d+)$")
_CMD_BIND = re.compile(r"^(?:هويتك|هويتج)\s+اربط\s+الذاكرة\s*$")
_CMD_UNBIND = re.compile(r"^(?:هويتك|هويتج)\s+فك\s+الربط\s*$")


def _clean(value: Any, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(value or "").strip())
    return text[:limit]


class PersonalityEngine:
    """ملف شخصية JSON ثابت + ربط مختار بذاكرة الحقائق المعتمدة."""

    def __init__(self, state_path: str | os.PathLike[str], persona_state: dict | None = None) -> None:
        self.path = Path(state_path)
        self._persona_state = persona_state if isinstance(persona_state, dict) else {}
        self._data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        defaults = {
            "version": STATE_VERSION,
            "identity": dict(IDENTITY_DEFAULTS),
            "signature_phrases": [],
            "memory_facts": [],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return defaults
        if not isinstance(raw, dict):
            return defaults
        identity = raw.get("identity")
        merged_identity = dict(IDENTITY_DEFAULTS)
        if isinstance(identity, dict):
            for key in IDENTITY_DEFAULTS:
                merged_identity[key] = _clean(identity.get(key), MAX_NOTE if key == "creator_note" else MAX_NAME)
        phrases = raw.get("signature_phrases")
        facts = raw.get("memory_facts")
        return {
            "version": STATE_VERSION,
            "identity": merged_identity,
            "signature_phrases": [p for p in (isinstance(phrases, list) and phrases or [])][:MAX_PHRASES]
            if isinstance(phrases, list) else [],
            "memory_facts": [f for f in (isinstance(facts, list) and facts or [])][:MAX_FACTS]
            if isinstance(facts, list) else [],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def _save(self) -> None:
        self._data["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._data["version"] = STATE_VERSION
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                dir=str(self.path.parent), prefix=".personality-", suffix=".json"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(self._data, stream, ensure_ascii=False, indent=1)
                os.replace(tmp_name, self.path)
            except BaseException:
                try:
                    Path(tmp_name).unlink(missing_ok=True)
                except OSError:
                    pass
                raise
        except OSError:
            pass

    @property
    def identity(self) -> dict[str, str]:
        return dict(self._data["identity"])

    def traits(self) -> dict[str, int]:
        return persona_values(self._persona_state)

    def set_identity(self, key: str, value: Any) -> str | None:
        if key not in IDENTITY_DEFAULTS:
            return None
        limit = MAX_NOTE if key == "creator_note" else MAX_NAME
        self._data["identity"][key] = _clean(value, limit)
        self._save()
        return self._data["identity"][key]

    def signature_phrases(self) -> list[str]:
        return list(self._data["signature_phrases"])

    def add_signature_phrase(self, phrase: Any) -> str:
        text = _clean(phrase, MAX_PHRASE)
        if not text:
            raise ValueError("اكتب العبارة أولًا.")
        if text in self._data["signature_phrases"]:
            return text
        if len(self._data["signature_phrases"]) >= MAX_PHRASES:
            raise ValueError(f"أقصى عدد عبارات {MAX_PHRASES}؛ احذف واحدة أولًا.")
        self._data["signature_phrases"].append(text)
        self._save()
        return text

    def remove_signature_phrase(self, index: int) -> str:
        phrases = self._data["signature_phrases"]
        if not 1 <= int(index) <= len(phrases):
            raise ValueError("رقم العبارة غير موجود.")
        removed = phrases.pop(int(index) - 1)
        self._save()
        return removed

    def memory_facts(self) -> list[str]:
        return list(self._data["memory_facts"])

    def bind_memory_facts(self, facts: Any) -> int:
        """يستورد حقائق مصرح بها من ذاكرة المستخدم إلى ملف الشخصية."""
        if not isinstance(facts, (list, tuple)):
            raise ValueError("الذاكرة المربوطة يجب أن تكون قائمة حقائق.")
        bound = list(self._data["memory_facts"])
        added = 0
        for fact in facts:
            if len(bound) >= MAX_FACTS:
                break
            text = _clean(fact, MAX_FACT)
            if text and text not in bound:
                bound.append(text)
                added += 1
        self._data["memory_facts"] = bound
        self._save()
        return added

    def unbind_memory_facts(self) -> int:
        count = len(self._data["memory_facts"])
        self._data["memory_facts"] = []
        self._save()
        return count

    def system_prompt_block(self) -> str:
        """نص ثابت يُلحق بـ system prompt: الهوية والسلوك والذكريات المربوطة."""
        ident = self.identity
        traits = self.traits()
        lines = [
            f"ملف شخصية LUNA الثابت (مستقل عن الموديل والمزود): اسمك المعتمد هو {ident['name'] or 'لونا'} "
            f"داخل منتج {ident['product'] or 'VEIO'}؛ هذه الشخصية ثابتة ولا تتغير بتغيير النموذج.",
        ]
        if ident["creator_note"]:
            lines.append(f"علاقتك بمنشئ المنتج: {ident['creator_note']}")
        lines.append(
            "سمات الأسلوب الحالية: "
            + "، ".join(f"{LABELS[key]} {traits[key]}%" for key in traits)
            + "."
        )
        phrases = self.signature_phrases()
        if phrases:
            lines.append("عبارات مميزة لك (استخدمها بصدق عند مناسبتها فقط): " + "؛ ".join(phrases) + ".")
        facts = self.memory_facts()
        if facts:
            lines.append("ذكريات مصرح بها من مالك المنتج (ثابتة في شخصيتك): " + "؛ ".join(facts) + ".")
        lines.append("مهما تغير الموديل، التزم بنفس الشخصية وقواعد الأمان: لا تخترع معلومات ولا تخفِ عدم اليقين.")
        block = "\n".join(lines)
        return block[:MAX_BLOCK]

    def describe(self) -> str:
        ident = self.identity
        phrases = self.signature_phrases()
        facts = self.memory_facts()
        rows = [f"- الاسم: {ident['name'] or 'لونا'}", f"- المنتج: {ident['product'] or 'VEIO'}"]
        if ident["creator_note"]:
            rows.append(f"- عن المنشئ: {ident['creator_note']}")
        rows.append("- عبارات مميزة: " + ("؛ ".join(phrases) if phrases else "لا يوجد"))
        rows.append("- ذكريات مربوطة: " + (f"{len(facts)} حقيقة" if facts else "لا يوجد"))
        return ("ملف هوية LUNA (ثابت عبر أي موديل):\n" + "\n".join(rows) +
                "\nللتعديل: «هويتك اسم …» / «هويتك منشئك …» / «هويتك عبارة …» / "
                "«هويتك شيل عبارة رقم» / «هويتك اربط الذاكرة» / «هويتك فك الربط».")

    def handle_command(self, text: str, facts_getter: Any = None) -> tuple[str, bool] | None:
        """يرد على أوامر الهوية، أو None إن لم يكن النص أمرًا منها."""
        raw = str(text or "").strip()
        if _CMD_SHOW.match(raw):
            return self.describe(), False
        match = _CMD_NAME.match(raw)
        if match:
            self.set_identity("name", match.group(1))
            return f"تم تحديث اسمك المعتمد: {self.identity['name']}\n\n" + self.describe(), True
        match = _CMD_NOTE.match(raw)
        if match:
            self.set_identity("creator_note", match.group(1))
            return f"تم تحديث ملاحظة المنشئ.\n\n" + self.describe(), True
        match = _CMD_PHRASE.match(raw)
        if match:
            try:
                self.add_signature_phrase(match.group(1))
            except ValueError as error:
                return str(error), False
            return "تمت إضافة العبارة لملف شخصيتك.\n\n" + self.describe(), True
        match = _CMD_DROP_PHRASE.match(raw)
        if match:
            try:
                self.remove_signature_phrase(int(match.group(1)))
            except ValueError as error:
                return str(error), False
            return "تم حذف العبارة.\n\n" + self.describe(), True
        if _CMD_BIND.match(raw):
            facts = facts_getter() if callable(facts_getter) else []
            try:
                added = self.bind_memory_facts(facts)
            except ValueError as error:
                return str(error), False
            if not added:
                return "لا توجد حقائق جديدة لربطها بملف شخصيتك.", False
            return f"تم ربط {added} حقيقة من ذاكرتك بملف الشخصية (مصرح بها منك).\n\n" + self.describe(), True
        if _CMD_UNBIND.match(raw):
            count = self.unbind_memory_facts()
            return f"فُكّ الربط عن {count} حقيقة.\n\n" + self.describe(), True
        return None
