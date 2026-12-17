# -*- coding: utf-8 -*-
"""دمج قوائم مزامنة الرفيق مع قائمة الخادم المحلي.

قاعدة الدمج: الخادم مرجع الحقيقة للحقول الخادمية، والرفيق
مرجع الحقيقة لطوابع القراءة المحلية. لا تُحذف بنود الطرف
الآخر صامتًا — تعارض الحقول يُحل بأحدث طابع زمني.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Item:
    """بند مزامنة: معرف، حقول، طابع تعديل، مقروء محليًا."""

    item_id: str
    fields: dict[str, str] = field(default_factory=dict)
    modified_at: float = 0.0
    read_locally: bool = False


class MergeConflict(Exception):
    """تعارض لا يُحل تلقائيًا (طابعان متساويان وقيم مختلفة)."""


def merge_items(server_items: list[Item], device_items: list[Item]) -> tuple[list[Item], list[str]]:
    """دمج قائمتين: يعيد القائمة المدموجة وقائمة أسماء القرارات.

    القواعد:
    - بند موجود في طرف واحد: يُقبل كما هو.
    - موجود في الطرفين: أحدث modified_at يفوز حقلًا حقلًا.
    - تعارض تساوٍ زمني بقيم مختلفة: MergeConflict (لا صمت).
    - read_locally: يفوز true من أي طرف (القراءة تراكمية).
    """
    decisions: list[str] = []
    server_map = {i.item_id: i for i in server_items}
    device_map = {i.item_id: i for i in device_items}
    if len(server_map) != len(server_items) or len(device_map) != len(device_items):
        raise ValueError("معرفات مكررة داخل قائمة واحدة")

    merged: dict[str, Item] = {}
    for item_id in sorted(set(server_map) | set(device_map)):
        s = server_map.get(item_id)
        d = device_map.get(item_id)
        if s is not None and d is None:
            merged[item_id] = Item(item_id, dict(s.fields), s.modified_at, s.read_locally)
            decisions.append(item_id + ": من الخادم فقط")
            continue
        if s is None and d is not None:
            merged[item_id] = Item(item_id, dict(d.fields), d.modified_at, d.read_locally)
            decisions.append(item_id + ": من الرفيق فقط")
            continue
        # موجود في الطرفين
        fields = dict(s.fields)
        for k, dv in d.fields.items():
            sv = fields.get(k)
            if sv is None:
                fields[k] = dv
                decisions.append(item_id + "/" + k + ": من الرفيق (جديد)")
            elif sv == dv:
                pass
            elif d.modified_at > s.modified_at:
                fields[k] = dv
                decisions.append(item_id + "/" + k + ": من الرفيق (أحدث)")
            elif s.modified_at > d.modified_at:
                decisions.append(item_id + "/" + k + ": من الخادم (أحدث)")
            else:
                raise MergeConflict(item_id + "/" + k + ": طابعان متساويان بقيم مختلفة")
        merged[item_id] = Item(
            item_id,
            fields,
            max(s.modified_at, d.modified_at),
            s.read_locally or d.read_locally,
        )
        decisions.append(item_id + ": مدموج")
    out = [merged[k] for k in sorted(merged)]
    return out, decisions


def summarize(merged: list[Item]) -> dict[str, int]:
    """ملخص عددي: البنود، المقروء، غير المقروء."""
    reads = sum(1 for i in merged if i.read_locally)
    return {"total": len(merged), "read": reads, "unread": len(merged) - reads}
