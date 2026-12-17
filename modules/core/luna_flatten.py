"""luna_flatten — تسطيح وتغليف الهياكل المتداخلة.

قوائم وقواميس عميقة بمسارات مفاتيح قابلة للعكس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def flatten_list(data, depth=None):
    "يسطّح قوائم متداخلة إلى عمق محدد أو كامل."
    out = []
    for item in data:
        if isinstance(item, list) and (depth is None or depth > 0):
            sub = flatten_list(item, None if depth is None else depth - 1)
            out.extend(sub)
        else:
            out.append(item)
    return out


def flatten_dict(data, sep=".", prefix=""):
    "يسطّح قاموسًا متداخلًا بمسارات مفاتيح."
    out = {}
    for key, value in data.items():
        path = prefix + sep + str(key) if prefix else str(key)
        if isinstance(value, dict) and value:
            out.update(flatten_dict(value, sep, path))
        else:
            out[path] = value
    return out


def unflatten_dict(data, sep="."):
    "يعيد بناء قاموس متداخل من مسارات."
    out = {}
    for path, value in data.items():
        parts = str(path).split(sep)
        node = out
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise ValueError("path conflict at: " + part)
        node[parts[-1]] = value
    return out


def nested_get(data, path, default=None, sep="."):
    "يقرأ قيمة بمسار."
    node = data
    for part in str(path).split(sep):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return default
    return node


def nested_set(data, path, value, sep="."):
    "يضبط قيمة بمسار وينشئ الوسطاء."
    parts = str(path).split(sep)
    node = data
    for part in parts[:-1]:
        nxt = node.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            node[part] = nxt
        node = nxt
    node[parts[-1]] = value
    return data


def nested_delete(data, path, sep="."):
    "يحذف مفتاحًا بمسار؛ يرجع True لو حُذف."
    parts = str(path).split(sep)
    node = data
    for part in parts[:-1]:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    if isinstance(node, dict) and parts[-1] in node:
        del node[parts[-1]]
        return True
    return False


def paths(data, sep=".", prefix=""):
    "كل المسارات الورقية."
    out = []
    if isinstance(data, dict):
        for key, value in data.items():
            path = prefix + sep + str(key) if prefix else str(key)
            if isinstance(value, dict) and value:
                out.extend(paths(value, sep, path))
            else:
                out.append(path)
    return out


def depth_of(data):
    "عمق الهيكل المتداخل."
    if isinstance(data, dict):
        if not data:
            return 1
        return 1 + max(depth_of(v) for v in data.values())
    if isinstance(data, list):
        if not data:
            return 1
        return 1 + max(depth_of(v) for v in data)
    return 0


def count_leaves(data):
    "عدد القيم الورقية."
    if isinstance(data, dict):
        return sum(count_leaves(v) for v in data.values())
    if isinstance(data, list):
        return sum(count_leaves(v) for v in data)
    return 1


__all__ = [
    "flatten_list", "flatten_dict", "unflatten_dict", "nested_get",
    "nested_set", "nested_delete", "paths", "depth_of", "count_leaves",
]
