"""luna_dict_flatten — تسطيح واستعادة القواميس.

مسارات نقطية ذهابًا وإيابًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def flatten(data, prefix="", separator="."):
        "يسطّح قاموسًا متداخلًا إلى مسارات."
        out = {}
        for key, value in data.items():
                path = str(prefix) + str(key) if not prefix else prefix + separator + str(key)
                if isinstance(value, dict) and value:
                        out.update(flatten(value, path, separator))
                else:
                        out[path] = value
        return out


def unflatten(flat, separator="."):
        "يستعيد الهيكل المتداخل."
        out = {}
        for path, value in flat.items():
                parts = str(path).split(str(separator))
                node = out
                for part in parts[:-1]:
                        node = node.setdefault(part, {})
                        if not isinstance(node, dict):
                                raise ValueError("path collision at " + part)
                node[parts[-1]] = value
        return out


def roundtrip(data, separator="."):
        "تسطيح ثم استعادة."
        return unflatten(flatten(data, separator=separator), separator)


def depth_of(data):
        "أقصى عمق تداخل."
        if not isinstance(data, dict) or not data:
                return 0
        return 1 + max(depth_of(value) for value in data.values())


def paths_of(data, prefix=""):
        "كل المسارات كقوائم مفاتيح."
        out = []
        for key, value in data.items():
                path = [key] if not prefix else prefix + [key]
                if isinstance(value, dict) and value:
                        out.extend(paths_of(value, path))
                else:
                        out.append(path)
        return out


def get_path(data, path, default=None):
        "يقرأ قيمة عند مسار."
        node = data
        for part in path:
                if isinstance(node, dict) and part in node:
                        node = node[part]
                else:
                        return default
        return node


def set_path(data, path, value):
        "يكتب قيمة عند مسار مع بناء الوسطاء."
        node = data
        for part in path[:-1]:
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                        raise ValueError("path collides with scalar")
        node[path[-1]] = value
        return data


__all__ = [
        "flatten", "unflatten", "roundtrip", "depth_of", "paths_of",
        "get_path", "set_path",
]
