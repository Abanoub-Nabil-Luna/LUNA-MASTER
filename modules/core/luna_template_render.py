"""luna_template_render — قوالب نصية.

استبدال متغيرات في قالب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import re

PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def render(template, context):
        "يستبدل {{المتغير}} بقيمه."
        def replace(match):
                key = match.group(1)
                if key not in context:
                        raise KeyError("missing key " + key)
                return str(context[key])
        return PLACEHOLDER.sub(replace, str(template))


def find_placeholders(template):
        "قائمة أسماء المتغيرات بالترتيب."
        return PLACEHOLDER.findall(str(template))


def missing_keys(template, context):
        "المفاتيح الناقصة من السياق."
        return [key for key in find_placeholders(template) if key not in context]


def render_safe(template, context, default=""):
        "يستبدل الناقص بقيمة افتراضية."
        def replace(match):
                key = match.group(1)
                return str(context.get(key, default))
        return PLACEHOLDER.sub(replace, str(template))


def render_lines(template_lines, context):
        "يعرض سطور قالب متعددة."
        return [render(line, context) for line in template_lines]


__all__ = [
        "render", "find_placeholders", "missing_keys", "render_safe",
        "render_lines", "PLACEHOLDER",
]
