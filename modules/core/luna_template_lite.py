"""luna_template_lite — قوالب نصية بمتغيرات {{ }} وشروط وحد أدنى.

آمن بلا eval مع فلاتر بسيطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_VAR = _re.compile(r"\{\{\s*([\w.\u0600-\u06FF]+)\s*(?:\|\s*([\w:]+))?\s*\}\}")
_BLOCK = _re.compile(r"\{%\s*(if|for|endif|endfor)\s+([^%}]+)\s*%\}")


def render(template, context=None):
    "يعرض قالبًا بمتغيرات."
    context = context or {}
    text = _render_blocks(str(template or ""), context)
    return _render_vars(text, context)


def _lookup(context, path):
    node = context
    for part in path.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return None, False
    return node, True


def _apply_filter(value, filter_name):
    if filter_name == "upper":
        return str(value).upper()
    if filter_name == "lower":
        return str(value).lower()
    if filter_name == "trim":
        return str(value).strip()
    if filter_name == "len":
        return str(len(value))
    if filter_name and filter_name.startswith("default:"):
        return value if value not in (None, "") else filter_name.split(":", 1)[1]
    if filter_name:
        raise ValueError("unknown filter: " + filter_name)
    return value


def _render_vars(text, context):
    def replace(match):
        path, filter_name = match.group(1), match.group(2)
        value, found = _lookup(context, path)
        if not found or value is None:
            return ""
        value = _apply_filter(value, filter_name)
        return str(value)
    return _VAR.sub(replace, text)


def _truthy(value):
    return bool(value)


def _render_blocks(text, context):
    out = []
    pos = 0
    tokens = []
    for match in _BLOCK.finditer(text):
        tokens.append(("text", text[pos:match.start()]))
        tokens.append((match.group(1), match.group(2)))
        pos = match.end()
    tokens.append(("text", text[pos:]))

    index = 0
    while index < len(tokens):
        kind, payload = tokens[index]
        if kind == "text":
            out.append(payload)
            index += 1
        elif kind == "if":
            index += 1
            body, index = _collect_block(tokens, index, "endif")
            value, found = _lookup(context, payload)
            if _truthy(value if found else False):
                out.append(_expand_flat(body, context))
        elif kind == "for":
            var_name, collection = payload.split(" in ", 1)
            var_name = var_name.strip()
            index += 1
            body, index = _collect_block(tokens, index, "endfor")
            items, found = _lookup(context, collection.strip())
            if found and items:
                for item in items:
                    sub = dict(context)
                    sub[var_name] = item
                    out.append(_expand_flat(body, sub))
        else:
            raise ValueError("unbalanced block: " + kind)
    return "".join(out)


def _collect_block(tokens, index, end_kind):
    depth = 0
    body = []
    while index < len(tokens):
        kind, payload = tokens[index]
        if kind in ("if", "for"):
            depth += 1
            body.append((kind, payload))
        elif kind == end_kind:
            if depth == 0:
                return body, index + 1
            depth -= 1
            body.append((kind, payload))
        else:
            body.append((kind, payload))
        index += 1
    raise ValueError("unclosed block, missing " + end_kind)


def _expand_flat(body, context):
    "يوسّع نصوصًا وبلوكات داخلية بسيطة (if/for مسنested)."
    parts = []
    index = 0
    while index < len(body):
        item = body[index]
        if isinstance(item, str):
            parts.append(item)
            index += 1
            continue
        kind, payload = item
        if kind == "if":
            inner = []
            index += 1
            depth = 0
            while index < len(body):
                sub = body[index]
                if isinstance(sub, tuple):
                    if sub[0] in ("if", "for"):
                        depth += 1
                    elif sub[0] == "endif":
                        if depth == 0:
                            index += 1
                            break
                        depth -= 1
                    elif sub[0] == "endfor":
                        if depth == 0:
                            index += 1
                            break
                        depth -= 1
                inner.append(sub)
                index += 1
            value, found = _lookup(context, payload)
            if _truthy(value if found else False):
                parts.append(_expand_flat(inner, context))
        elif kind == "for":
            var_name, collection = payload.split(" in ", 1)
            var_name = var_name.strip()
            inner = []
            index += 1
            depth = 0
            while index < len(body):
                sub = body[index]
                if isinstance(sub, tuple):
                    if sub[0] in ("if", "for"):
                        depth += 1
                    elif sub[0] == "endfor":
                        if depth == 0:
                            index += 1
                            break
                        depth -= 1
                    elif sub[0] == "endif":
                        if depth == 0:
                            index += 1
                            break
                        depth -= 1
                inner.append(sub)
                index += 1
            items, found = _lookup(context, collection.strip())
            if found and items:
                for item2 in items:
                    sub_ctx = dict(context)
                    sub_ctx[var_name] = item2
                    parts.append(_expand_flat(inner, sub_ctx))
        else:
            index += 1
    return "".join(parts)


def extract_variables(template):
    "أسماء المتغيرات المستخدمة."
    names = set()
    for match in _VAR.finditer(str(template or "")):
        names.add(match.group(1).split(".")[0])
    return sorted(names)


def validate(template):
    "يتحقق من توازن البلوكات."
    text = str(template or "")
    stack = []
    for match in _BLOCK.finditer(text):
        kind = match.group(1)
        if kind in ("if", "for"):
            stack.append(kind)
        elif kind in ("endif", "endfor"):
            expected = "if" if kind == "endif" else "for"
            if not stack or stack[-1] != expected:
                return False
            stack.pop()
    return not stack


__all__ = [
    "render", "extract_variables", "validate",
]
