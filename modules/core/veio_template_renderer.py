# -*- coding: utf-8 -*-
"""مُصيّر قوالب بسيط (S-ADJ) — استبدال رموز آمن.

التقارير تحتاج قوالب؛ هذا المصيّر يستبدل {مفتاح} بقيم مررة،
يتحقق من القوالب (أقواس متوازنة، مفاتيح معلنة)، ويمنع
التوسع المتسلسل — بلا ساعة ولا I/O ولا eval.

العقد:
- القالب: نص بمفاتيح {name} — قوس مفتوح بلا إغلاق ⇒ خطأ.
- القيم: قاموس؛ مفتاح غائب ⇒ خطأ يذكر المفتاح.
- نتيجة الاستبدال لا يُعاد فحصها (لا توسع متسلسل) — قيمة
  تحمل {مفتاح} تبقى حرفية.
- مفاتيح فارغة {} ⇒ خطأ.
"""
from __future__ import annotations

import re

__all__ = ["TemplateRenderer", "TemplateError", "MAX_TEMPLATE_LEN", "_KEY_RE"]

_KEY_RE = re.compile(r"\{([^{}]*)\}")
MAX_TEMPLATE_LEN = 10_000


class TemplateError(ValueError):
    """قالب تالف — رسائل عربية."""


class TemplateRenderer:
    """مصيّر قوالب آمن — حتمي بالكامل."""

    def __init__(self, max_template_len: object = MAX_TEMPLATE_LEN) -> None:
        if not isinstance(max_template_len, int) or isinstance(max_template_len, bool) \
                or max_template_len < 10:
            raise TemplateError(f"حد الطول ≥10: {max_template_len!r}")
        self._max_len = max_template_len

    def validate(self, template: object) -> "None":
        """يتحقق من القالب: نوع، طول، أقواس متوازنة، مفاتيح غير فارغة."""
        if not isinstance(template, str):
            raise TemplateError("القالب سلسلة")
        if len(template) > self._max_len:
            raise TemplateError(f"القالب أطول من {self._max_len}")
        depth = 0
        index = 0
        while index < len(template):
            char = template[index]
            if char == "{":
                if index + 1 < len(template) and template[index + 1] == "{":
                    index += 2  # {{ حرفية
                    continue
                depth += 1
            elif char == "}":
                if index + 1 < len(template) and template[index + 1] == "}":
                    index += 2
                    continue
                if depth == 0:
                    raise TemplateError(f"قوس إغلاق بلا فتح عند {index}")
                depth -= 1
            index += 1
        if depth != 0:
            raise TemplateError("قوس فتح بلا إغلاق")
        for match in _KEY_RE.finditer(template):
            if not match.group(1).strip():
                raise TemplateError("مفتاح فارغ {}")
            if "{" in match.group(1) or "}" in match.group(1):
                raise TemplateError("مفتاح متداخل")

    def render(self, template: object, values: object) -> str:
        """يصيّر القالب بقيم — غائب/تالف ⇒ خطأ واضح."""
        self.validate(template)
        if not isinstance(values, dict):
            raise TemplateError("القيم قاموس")
        result = []
        index = 0
        length = len(template)
        while index < length:
            char = template[index]
            if char == "{" and index + 1 < length and template[index + 1] == "{":
                result.append("{")
                index += 2
                continue
            if char == "}" and index + 1 < length and template[index + 1] == "}":
                result.append("}")
                index += 2
                continue
            if char == "{":
                end = template.find("}", index)
                key = template[index + 1:end].strip()
                if key not in values:
                    raise TemplateError(f"مفتاح غائب في القيم: {key}")
                value = values[key]
                if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                    raise TemplateError(f"قيمة غير نصية-آمنة للمفتاح {key}: {type(value).__name__}")
                result.append(str(value))
                index = end + 1
                continue
            result.append(char)
            index += 1
        return "".join(result)

    def keys(self, template: object) -> "list":
        """مفاتيح القالب بترتيب الظهور بلا تكرار."""
        self.validate(template)
        seen = []
        for match in _KEY_RE.finditer(template):
            key = match.group(1).strip()
            if key not in seen:
                seen.append(key)
        return seen
