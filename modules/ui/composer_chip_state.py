# -*- coding: utf-8 -*-
"""حالة أزرار Memory/Team تحت صندوق الكتابة — منطق صرف بلا Qt (المرحلتان 3 و4).

عقد الرسالة الواحدة:
* Memory: مفعّل افتراضيًا وفق تفضيل المستخدم، والتعطيل لهذه الرسالة فقط
  ولا يحذف أي بيانات.
* Team: للرسالة الحالية فقط — يُصفَّر بعد الإرسال (after_send) ولا يغيّر
  المحادثات الأخرى.
اللوحات تعرض ملخص ما استُرجع ومصادره والتعارضات — لا تُغرق الواجهة بالتاريخ.
"""
from __future__ import annotations

from typing import Any


class ComposerChipState:
    """حالة الرقاقتين للرسالة الحالية — بلا Qt ليمكن اختبارها headless."""

    def __init__(self, memory_default: bool = True) -> None:
        self.memory_default = bool(memory_default)
        self.memory_enabled = self.memory_default
        self.team_enabled = False

    def toggle_memory(self) -> bool:
        self.memory_enabled = not self.memory_enabled
        return self.memory_enabled

    def toggle_team(self) -> bool:
        self.team_enabled = not self.team_enabled
        return self.team_enabled

    def for_message(self) -> dict:
        return {"memory": self.memory_enabled, "team": self.team_enabled}

    def consume_memory_request(self) -> bool:
        """استهلاك اختيار Memory لهذه الرسالة ثم إعادة تفضيل المستخدم الافتراضي."""
        requested = bool(self.memory_enabled)
        self.memory_enabled = self.memory_default
        return requested

    def consume_team_request(self) -> bool:
        """استهلاك اختيار Team للرسالة الحالية ثم إطفاؤه — لا يتسرب للرسالة التالية."""
        requested = bool(self.team_enabled)
        self.team_enabled = False
        return requested

    def after_send(self) -> None:
        """إعادة رقاقتي Memory وTeam إلى تفضيل الرسالة التالية بعد الإرسال."""
        self.consume_memory_request()
        self.consume_team_request()

    def build_memory_payload(self, retrieved: Any, enabled: bool | None = None) -> dict:
        items: list = []
        for row in list(retrieved or [])[:20]:
            if not isinstance(row, dict):
                continue
            text = str(row.get("text") or "").strip()
            if not text:
                continue
            items.append({
                "text": text[:300],
                "source_session": str(row.get("source_session")
                                      or row.get("session") or "غير معروف")[:80],
                "date": str(row.get("date") or "")[:19],
                "kind": str(row.get("kind") or "fact"),
                "superseded": bool(row.get("superseded")),
                "conflict": bool(row.get("conflict")),
            })
        conflicts = [item for item in items if item["conflict"]]
        superseded = [item for item in items if item["superseded"]]
        return {
            "enabled": self.memory_enabled if enabled is None else bool(enabled),
            "items": items,
            "conflicts": conflicts,
            "superseded": superseded,
            "sources": sorted({item["source_session"] for item in items}),
        }

    @staticmethod
    def format_memory_summary(payload: dict) -> str:
        if not payload.get("enabled"):
            return "الذاكرة معطّلة لهذه الرسالة فقط — لم يُسترجع أي سياق (ولا حذف لأي بيانات)."
        items = payload.get("items") or []
        if not items:
            return "الذاكرة مفعّلة — لا معلومات سابقة ذات صلة واضحة بهذه الرسالة."
        sources = payload.get("sources") or []
        lines = ["استُرجع " + str(len(items)) + " عنصرًا من "
                 + str(len(sources)) + " محادثة: " + ", ".join(sources[:3])]
        for item in items[:5]:
            if item["conflict"]:
                prefix = "⚠️ متعارضة"
            elif item["superseded"]:
                prefix = "♻️ استُبدلت بأحدث"
            else:
                prefix = "•"
            lines.append(prefix + " [" + item["source_session"] + " "
                         + item["date"] + "] " + item["text"][:120])
        if payload.get("conflicts"):
            lines.append("تنبيه: توجد معلومات متعارضة — الأحدث هو المعتمد.")
        return "\n".join(lines)

    @staticmethod
    def format_team_summary(team_status: dict) -> str:
        if not team_status:
            return "لا يوجد فريق نشط."
        lines = ["الفريق " + str(team_status.get("id", "?")) + " — الحالة: "
                 + str(team_status.get("status", "?"))]
        for task in team_status.get("tasks", []):
            lines.append("• " + str(task.get("role", "?")) + " — "
                         + str(task.get("state", "?"))
                         + " (اعتماديات: " + str(len(task.get("depends_on", []) or [])) + ")")
        review = str(team_status.get("review_output") or "")
        if review:
            lines.append("المراجعة: " + review[:200])
        note = str(team_status.get("note") or "")
        if note:
            lines.append("ملاحظة: " + note[:200])
        return "\n".join(lines)

    @staticmethod
    def format_providers(availability: dict) -> str:
        if not availability or not availability.get("roles"):
            return "لا توجد معلومات مزودين — راجع إعداد LOKY_TASK_PROVIDER_MAP."
        ready = [row for row in availability["roles"] if row.get("ready")]
        distinct = sorted({row["provider"] for row in ready})
        lines = ["المزودون الجاهزون: " + str(len(distinct))
                 + " — الأدوار الجاهزة: " + str(len(ready)) + "/"
                 + str(len(availability["roles"]))]
        for row in availability["roles"]:
            lines.append("• " + row["role"] + " → " + row["provider"]
                         + (" (جاهز)" if row["ready"] else " (غير جاهز)"))
        if not availability.get("allow_cloud"):
            lines.append("وضع الخصوصية: مسارات محلية فقط.")
        return "\n".join(lines)


__all__ = ["ComposerChipState"]
