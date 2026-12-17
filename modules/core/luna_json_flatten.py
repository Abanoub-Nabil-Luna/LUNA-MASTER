"""luna_json_flatten — تسطيح هياكل JSON مع المصفوفات.

مسارات مفهرسة بأسلوب jq مبسط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def flatten_json(data, separator="."):
        "يسطّح كائنات ومصفوفات إلى مسارات مفهرسة."
        out = {}

        def walk(node, prefix):
                if isinstance(node, dict):
                        if not node:
                                out[prefix or "$"] = {}
                                return
                        for key, value in node.items():
                                path = "$" if not prefix else prefix
                                walk(value, path + separator + str(key))
                elif isinstance(node, list):
                        if not node:
                                out[prefix] = []
                                return
                        for index, value in enumerate(node):
                                walk(value, prefix + "[" + str(index) + "]")
                else:
                        out[prefix] = node

        walk(data, "$")
        return out


def unflatten_json(flat, separator="."):
        "يستعيد الهيكل من مسارات مفهرسة."
        root = None

        def parse_path(path):
                parts = []
                body = path[1:] if path.startswith("$") else path
                buffer = ""
                index = 0
                while index < len(body):
                        char = body[index]
                        if char == separator:
                                if buffer:
                                        parts.append(("key", buffer))
                                buffer = ""
                        elif char == "[":
                                if buffer:
                                        parts.append(("key", buffer))
                                        buffer = ""
                                end = body.find("]", index)
                                if end == -1:
                                        raise ValueError("bad index path")
                                parts.append(("index", int(body[index + 1:end])))
                                index = end
                        else:
                                buffer += char
                        index += 1
                if buffer:
                        parts.append(("key", buffer))
                return parts

        for path, value in flat.items():
                parts = parse_path(path)
                if root is None:
                        root = {} if parts[0][0] == "key" else []
                node = root
                for position, (kind, key) in enumerate(parts):
                        last = position == len(parts) - 1
                        if last:
                                node[key] = value
                        else:
                                next_kind = parts[position + 1][0]
                                default = {} if next_kind == "key" else []
                                if kind == "key":
                                        node = node.setdefault(key, default)
                                else:
                                        while len(node) <= key:
                                                node.append(None)
                                        if node[key] is None:
                                                node[key] = default
                                        node = node[key]
        return root


def json_type(value):
        "نوع JSON نصيًا."
        if value is None:
                return "null"
        if isinstance(value, bool):
                return "boolean"
        if isinstance(value, (int, float)):
                return "number"
        if isinstance(value, str):
                return "string"
        if isinstance(value, list):
                return "array"
        return "object"


def leaf_count(data):
        "عدد الأوراق."
        if isinstance(data, dict):
                return sum(leaf_count(v) for v in data.values()) or (1 if not data else 0)
        if isinstance(data, list):
                return sum(leaf_count(v) for v in data) or (1 if not data else 0)
        return 1


__all__ = ["flatten_json", "unflatten_json", "json_type", "leaf_count"]
