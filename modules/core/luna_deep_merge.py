"""luna_deep_merge — دمج عميق للقواميس.

قواعد صريحة للتعارض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def deep_merge(base, override, lists="extend"):
        "يدمج قاموسين بعمق مع سياسة للقوائم."
        if lists not in ("extend", "replace"):
                raise ValueError("lists policy must be extend or replace")
        out = dict(base)
        for key, value in override.items():
                if key in out and isinstance(out[key], dict) and isinstance(value, dict):
                        out[key] = deep_merge(out[key], value, lists)
                elif key in out and isinstance(out[key], list) and isinstance(value, list) and lists == "extend":
                        out[key] = out[key] + list(value)
                else:
                        out[key] = value
        return out


def merge_many(dicts, lists="extend"):
        "يدمج سلسلة قواميس بالترتيب."
        out = {}
        for item in dicts:
                out = deep_merge(out, item, lists)
        return out


def diff_keys(a, b):
        "مفاتيح موجودة في أحدهما دون الآخر."
        keys_a = set(a)
        keys_b = set(b)
        return {"only_a": sorted(keys_a - keys_b), "only_b": sorted(keys_b - keys_a)}


def changed_values(a, b):
        "مفاتيح الع уровень الأول التي تغيرت قيمتها."
        changed = []
        for key in a:
                if key in b and a[key] != b[key]:
                        changed.append(key)
        return sorted(changed)


def flatten_overrides(base, override):
        "يرجع مسارات التغيير بين قاموسين."
        out = []
        for key, value in override.items():
                if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                        for sub_path in flatten_overrides(base[key], value):
                                out.append([key] + sub_path)
                elif key not in base or base[key] != value:
                        out.append([key])
        return out


def apply_overrides(base, overrides):
        "يطبق قائمة مسارات وقيم."
        base = dict(base)
        for path, value in overrides:
                node = base
                for part in path[:-1]:
                        node = node.setdefault(part, {})
                        if not isinstance(node, dict):
                                raise ValueError("path collides with scalar")
                node[path[-1]] = value
        return base


__all__ = [
        "deep_merge", "merge_many", "diff_keys", "changed_values",
        "flatten_overrides", "apply_overrides",
]
