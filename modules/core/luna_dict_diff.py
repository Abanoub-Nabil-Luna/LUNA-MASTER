"""luna_dict_diff — فرق القواميس.

مقارنة قاموسين بالمفاتيح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def dict_diff(old, new):
        "فرق قاموسين: مضاف/محذوف/معدل."
        added = sorted(k for k in new if k not in old)
        removed = sorted(k for k in old if k not in new)
        changed = sorted(k for k in old if k in new and old[k] != new[k])
        return {"added": added, "removed": removed, "changed": changed}


def same_keys(a, b):
        "هل لهما نفس المفاتيح؟"
        return set(a) == set(b)


def values_equal(a, b, keys):
        "هل القيم متساوية للمفاتيح المحددة؟"
        return all(a.get(k) == b.get(k) for k in keys)


def changed_only(old, new):
        "قاموس القيم الجديدة للمفاتيح المعدلة فقط."
        return {k: new[k] for k in old if k in new and old[k] != new[k]}


def diff_summary(old, new):
        "ملخص نصي للفرق."
        diff = dict_diff(old, new)
        return {
                "added_count": len(diff["added"]),
                "removed_count": len(diff["removed"]),
                "changed_count": len(diff["changed"]),
        }


__all__ = [
        "dict_diff", "same_keys", "values_equal", "changed_only", "diff_summary",
]
