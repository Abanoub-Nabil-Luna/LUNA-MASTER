"""Catalog feature: LOKY-089 (التوثيق التلقائي).

توليد توثيق ماركداون حتمي من أحداث الجلسة — قوالب ثابتة بلا LLM وبلا
شبكة: أمانة كاملة، توثيق آلي قالبًا وليس فهمًا لغويًا، والمخرج نص قابل
للحفظ محليًا.
"""
from __future__ import annotations

from collections import OrderedDict

FEATURE_ID = "LOKY-089"
FEATURE_NAME = "التوثيق التلقائي للجلسات"

TYPE_LABELS_AR = {
    "command": "أوامر نُفِّذت",
    "decision": "قرارات",
    "file": "ملفات",
    "note": "ملاحظات",
}


def generate_session_doc(session: dict) -> str:
    """توثيق ماركداون حتمي: {title, date, events:[{type, detail}]} — بلا ادعاء فهم."""
    title = str((session or {}).get("title", "جلسة بدون عنوان"))
    date = str((session or {}).get("date", ""))
    events = (session or {}).get("events") or []
    grouped: "OrderedDict[str, list]" = OrderedDict()
    for ev in events:
        etype = str((ev or {}).get("type", "note"))
        detail = str((ev or {}).get("detail", "")).strip()
        if not detail:
            continue
        grouped.setdefault(etype, []).append(detail)
    lines = ["# توثيق الجلسة: " + title]
    if date:
        lines.append("")
        lines.append("التاريخ: " + date)
    for etype, details in grouped.items():
        lines.append("")
        lines.append("## " + TYPE_LABELS_AR.get(etype, etype))
        for d in details:
            lines.append("- " + d)
    lines.append("")
    lines.append("---")
    lines.append(
        "ملخص آلي قالبًا حتمي من أحداث الجلسة ("
        + str(len(events))
        + " حدثًا) — بلا فهم لغوي ولا LLM."
    )
    return "\n".join(lines)


__all__ = ["FEATURE_ID", "FEATURE_NAME", "TYPE_LABELS_AR", "generate_session_doc"]
