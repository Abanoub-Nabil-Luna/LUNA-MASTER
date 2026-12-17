"""luna_flatten_json_lite — تبسيط JSON.

تسطيح قواميس متداخلة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def flatten_dict(data, prefix="", separator="."):
        "يسطّح قاموسًا متداخلًا بمفاتيح مرصوفة."
        out = {}
        if isinstance(data, dict):
            for key, value in data.items():
                new_key = str(key) if not prefix else prefix + str(separator) + str(key)
                out.update(flatten_dict(value, new_key, separator))
        elif isinstance(data, list):
            for index, value in enumerate(data):
                new_key = prefix + str(separator) + str(index) if prefix else str(index)
                out.update(flatten_dict(value, new_key, separator))
        else:
            out[prefix] = data
        return out


def unflatten_dict(flat, separator="."):
        "يعيد بناء القاموس المتداخل."
        result = {}
        for key, value in flat.items():
            parts = str(key).split(str(separator))
            node = result
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = value
        return result


def flatten_depth(data, max_depth=1):
        "يسطّح حتى عمق محدد فقط."
        if max_depth <= 0:
                return data
        if isinstance(data, dict):
                out = {}
                for key, value in data.items():
                        if isinstance(value, dict):
                                inner = flatten_depth(value, max_depth - 1)
                                for inner_key, inner_value in inner.items():
                                        out[str(key) + "." + str(inner_key)] = inner_value
                        else:
                                out[str(key)] = value
                return out
        return data


def depth_of(data):
        "عمق البنية."
        if isinstance(data, dict):
                return 1 + max((depth_of(v) for v in data.values()), default=0)
        if isinstance(data, list):
                return 1 + max((depth_of(v) for v in data), default=0)
        return 0


def count_leaves(data):
        "عدد القيم الطرفية."
        if isinstance(data, dict):
                return sum(count_leaves(v) for v in data.values())
        if isinstance(data, list):
                return sum(count_leaves(v) for v in data)
        return 1


__all__ = [
        "flatten_dict", "unflatten_dict", "flatten_depth",
        "depth_of", "count_leaves",
]
