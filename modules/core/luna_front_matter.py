"""luna_front_matter — قراءة وتحليل ترويسات Markdown (front matter).

فواصل --- مع دعم YAML مبسط مدمج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def split_document(text):
    "يفصل ترويسة عن جسم؛ يرجع (نص_الترويسة، الجسم، هل_وجد)."
    data = str(text or "")
    if data.startswith("---"):
        match = _re.match(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?(.*)$", data, _re.S)
        if match:
            return match.group(1), match.group(2), True
    return "", data, False


def parse_scalar(raw):
    "يحلل قيمة YAML مبسطة."
    text = str(raw or "").strip()
    if text == "":
        return ""
    if text in ("null", "~"):
        return None
    if text in ("true", "True"):
        return True
    if text in ("false", "False"):
        return False
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part) for part in _split_list(inner)]
    if text.startswith("{") and text.endswith("}"):
        inner = text[1:-1].strip()
        result = {}
        if inner:
            for pair in _split_list(inner):
                key, _, value = pair.partition(":")
                result[key.strip()] = parse_scalar(value)
        return result
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text


def _split_list(inner):
    parts = []
    depth = 0
    current = []
    in_string = None
    for ch in inner:
        if in_string:
            current.append(ch)
            if ch == in_string:
                in_string = None
            continue
        if ch in "\"'":
            in_string = ch
            current.append(ch)
        elif ch in "[{":
            depth += 1
            current.append(ch)
        elif ch in "]}":
            depth -= 1
            current.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    if current:
        parts.append("".join(current))
    return [p.strip() for p in parts if p.strip()]


def parse_metadata(text):
    "يحلل الترويسة إلى قاموس (مسطح بسيط)."
    header, _body, found = split_document(text)
    if not found:
        return {}
    metadata = {}
    current_key = None
    for line in header.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        list_match = _re.match(r"^\s*-\s+(.+)$", line)
        if list_match and current_key:
            if not isinstance(metadata.get(current_key), list):
                metadata[current_key] = []
            metadata[current_key].append(parse_scalar(list_match.group(1)))
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if value == "":
            metadata[key] = []
            current_key = key
        else:
            metadata[key] = parse_scalar(value)
            current_key = None
    return metadata


def get_field(text, key, default=None):
    "يقرأ حقلًا من الترويسة."
    return parse_metadata(text).get(key, default)


def build_metadata(metadata):
    "يبني ترويسة من قاموس."
    lines = ["---"]
    for key, value in metadata.items():
        if isinstance(value, list):
            lines.append(str(key) + ":")
            for item in value:
                lines.append("  - " + _format_scalar(item))
        else:
            lines.append(str(key) + ": " + _format_scalar(value))
    lines.append("---")
    return "\n".join(lines) + "\n"


def _format_scalar(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    text = str(value)
    if any(ch in text for ch in ":#,[]{}") or not text:
        return '"' + text.replace('"', '\\"') + '"'
    return text


def update_field(text, key, value):
    "يحدّث أو يضيف حقلًا في الترويسة."
    metadata = parse_metadata(text)
    metadata[key] = value
    _header, body, found = split_document(text)
    if not found:
        return build_metadata(metadata) + "\n" + body
    return build_metadata(metadata) + "\n" + body


def has_front_matter(text):
    "هل يبدأ المستند بترويسة؟"
    _h, _b, found = split_document(text)
    return found


def strip_front_matter(text):
    "يعيد الجسم فقط."
    _header, body, _found = split_document(text)
    return body


__all__ = [
    "split_document", "parse_scalar", "parse_metadata", "get_field",
    "build_metadata", "update_field", "has_front_matter",
    "strip_front_matter",
]
