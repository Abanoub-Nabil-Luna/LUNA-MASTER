"""luna_json_patch — عمليات تصحيح JSON (RFC 6902 مجموعة فرعية).

add/remove/replace/move/copy/test بمسارات JSON Pointer. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_pointer(pointer):
    "يفكك مؤشر JSON Pointer إلى أجزاء."
    data = str(pointer or "")
    if data == "":
        return []
    if not data.startswith("/"):
        raise ValueError("pointer must start with /: " + data)
    parts = [p.replace("~1", "/").replace("~0", "~") for p in data.split("/")[1:]]
    return parts


def build_pointer(parts):
    "يبني مؤشرًا من أجزاء."
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def get(doc, pointer):
    "يقرأ قيمة بمؤشر."
    node = doc
    for part in parse_pointer(pointer):
        if isinstance(node, dict):
            if part not in node:
                raise ValueError("missing key: " + part)
            node = node[part]
        elif isinstance(node, list):
            index = _list_index(node, part)
            node = node[index]
        else:
            raise ValueError("cannot descend into scalar at: " + part)
    return node


def _list_index(node, part):
    if part == "-":
        raise ValueError("cannot use - for read")
    if not part.isdigit():
        raise ValueError("list index must be numeric: " + part)
    index = int(part)
    if index >= len(node):
        raise ValueError("index out of range: " + part)
    return index


def _set(doc, pointer, value, create=True):
    parts = parse_pointer(pointer)
    if not parts:
        return value
    node = doc
    for part in parts[:-1]:
        if isinstance(node, dict):
            if part not in node:
                if not create:
                    raise ValueError("missing key: " + part)
                node[part] = {}
            node = node[part]
        elif isinstance(node, list):
            node = node[_list_index(node, part)]
        else:
            raise ValueError("cannot descend into scalar at: " + part)
    last = parts[-1]
    if isinstance(node, dict):
        node[last] = value
    elif isinstance(node, list):
        if last == "-":
            node.append(value)
        else:
            index = _list_index(node, last)
            node[index] = value
    else:
        raise ValueError("cannot set on scalar")
    return doc


def _remove(doc, pointer):
    parts = parse_pointer(pointer)
    if not parts:
        raise ValueError("cannot remove root")
    node = doc
    for part in parts[:-1]:
        if isinstance(node, dict):
            if part not in node:
                raise ValueError("missing key: " + part)
            node = node[part]
        elif isinstance(node, list):
            node = node[_list_index(node, part)]
        else:
            raise ValueError("cannot descend into scalar")
    last = parts[-1]
    if isinstance(node, dict):
        if last not in node:
            raise ValueError("missing key: " + last)
        del node[last]
    elif isinstance(node, list):
        index = _list_index(node, last)
        node.pop(index)
    else:
        raise ValueError("cannot remove from scalar")
    return doc


def apply_op(doc, op):
    "يطبق عملية واحدة."
    if not isinstance(op, dict) or "op" not in op:
        raise ValueError("invalid operation")
    kind = op["op"]
    if kind == "add":
        return _set(doc, op["path"], op.get("value"))
    if kind == "remove":
        return _remove(doc, op["path"])
    if kind == "replace":
        if not _path_exists(doc, op["path"]):
            raise ValueError("replace target missing: " + op["path"])
        return _set(doc, op["path"], op.get("value"), create=False)
    if kind == "move":
        value = get(doc, op["from"])
        _remove(doc, op["from"])
        return _set(doc, op["path"], value)
    if kind == "copy":
        value = get(doc, op["from"])
        return _set(doc, op["path"], value)
    if kind == "test":
        current = get(doc, op["path"])
        if current != op.get("value"):
            raise ValueError("test failed at: " + op["path"])
        return doc
    raise ValueError("unknown op: " + str(kind))


def _path_exists(doc, pointer):
    try:
        get(doc, pointer)
        return True
    except ValueError:
        return False


def apply_patch(doc, ops):
    "يطبق سلسلة عمليات ويرجع (المستند، الأخطاء)."
    try:
        ops = list(ops)
    except TypeError:
        raise ValueError("ops must be iterable")
    current = doc
    applied = 0
    for op in ops:
        try:
            current = apply_op(current, op)
            applied += 1
        except ValueError as exc:
            return current, {"applied": applied, "error": str(exc), "op": op}
    return current, {"applied": applied, "error": None}


def diff(old, new, prefix=""):
    "يولّد عمليات patch بين مستندين."
    ops = []
    if isinstance(old, dict) and isinstance(new, dict):
        for key in old:
            if key not in new:
                ops.append({"op": "remove", "path": prefix + "/" + _esc(key)})
        for key in new:
            path = prefix + "/" + _esc(key)
            if key not in old:
                ops.append({"op": "add", "path": path, "value": new[key]})
            elif old[key] != new[key]:
                if isinstance(old[key], (dict, list)) and isinstance(new[key], (dict, list)):
                    ops.extend(diff(old[key], new[key], path))
                else:
                    ops.append({"op": "replace", "path": path, "value": new[key]})
    elif isinstance(old, list) and isinstance(new, list):
        for i in range(min(len(old), len(new))):
            path = prefix + "/" + str(i)
            if old[i] != new[i]:
                if isinstance(old[i], (dict, list)) and isinstance(new[i], (dict, list)):
                    ops.extend(diff(old[i], new[i], path))
                else:
                    ops.append({"op": "replace", "path": path, "value": new[i]})
        if len(new) > len(old):
            for i in range(len(old), len(new)):
                ops.append({"op": "add", "path": prefix + "/" + str(i), "value": new[i]})
        elif len(old) > len(new):
            for i in range(len(old) - 1, len(new) - 1, -1):
                ops.append({"op": "remove", "path": prefix + "/" + str(i)})
    elif old != new:
        ops.append({"op": "replace", "path": prefix or "/", "value": new})
    return ops


def _esc(token):
    return str(token).replace("~", "~0").replace("/", "~1")


__all__ = [
    "parse_pointer", "build_pointer", "get", "apply_op", "apply_patch",
    "diff",
]
