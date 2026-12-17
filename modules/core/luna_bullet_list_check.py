# -*- coding: utf-8 -*-
"""luna_bullet_list_check — مدقق وموحّد القوائم النقطية لنظام LUNA.

يفحص نصًا يحتوي قوائم نقطية (مثل ملاحظات الإصدار) ويكشف الخروق عن نمط موحد،
ويوفر تطبيعًا يجعل كل العلامات "- " مع إصلاح المسافات.

العقد:
1. العلامات المقبولة كنقاط: "-" و"*" و"\u2022" و"\u2013" متبوعة بمسافة، والبادئة مسافات.
2. check_bullet_issues تستقبل نصًا وتعيد قائمة رسائل عربية، كل رسالة تبدأ بـ"السطر N:".
   الخروق: علامة غير موحدة ("-" هو الموحد)، مسافات أو جدولة زائدة بعد العلامة،
   نقطة بلا نص، جدولة في البادئة، مسافات في نهاية السطر.
3. normalize_bullets تستقبل نصًا وتعيد نصًا مطبَّعًا:
   توحيد كل العلامات إلى "- "، طي المسافات الزائدة بعد العلامة إلى مسافة واحدة،
   استبدال كل جدولة في البادئة بمسافتين، إزالة المسافات الطرفية لكل سطر،
   حذف النقاط الفارغة بلا نص، وترك الأسطر غير النقطية والأسطر الفارغة كما هي.
4. النص الفارغ يعيد قائمة فارغة/نصًا فارغًا دون أخطاء.
5. أي نوع غير str يرفع BulletListCheckError (فئة فرعية من ValueError) برسالة عربية.
6. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

__all__ = ["BulletListCheckError", "check_bullet_issues", "normalize_bullets"]

_MARKERS = ("-", "*", "\u2022", "\u2013")


class BulletListCheckError(ValueError):
    """خطأ في مدخلات مدقق القوائم النقطية."""


def _split_marker(line):
    """إرجاع (البادئة، العلامة، ما بعد العلامة) إن كان السطر نقطة وإلا (None,None,None)."""
    stripped = line.lstrip(" ")
    indent = line[: len(line) - len(stripped)]
    for marker in _MARKERS:
        if stripped.startswith(marker):
            rest = stripped[len(marker):]
            if rest.startswith(" ") or rest.startswith("\t") or rest == "":
                return indent, marker, rest
    return None, None, None


def check_bullet_issues(text):
    """كشف خروقات النمط النقطي الموحد وإرجاع رسائل عربية مرقمة بالأسطر."""
    if not isinstance(text, str):
        raise BulletListCheckError("المدخل يجب أن يكون نصًا (str).")
    issues = []
    for n, line in enumerate(text.splitlines(), 1):
        indent, marker, rest = _split_marker(line)
        if marker is None:
            if "\t" in line.rstrip():
                issues.append("السطر {0}: جدولة في متن السطر غير النقطي.".format(n))
            if line != line.rstrip():
                issues.append("السطر {0}: مسافات زائدة في نهاية السطر.".format(n))
            continue
        if "\t" in indent:
            issues.append("السطر {0}: جدولة في البادئة، استخدم مسافات.".format(n))
        if marker != "-":
            issues.append(
                "السطر {0}: علامة نقطية غير موحدة ({1}) والموحد هو -.".format(n, marker)
            )
        after = rest.lstrip(" ")
        if after == "":
            issues.append("السطر {0}: نقطة بلا نص.".format(n))
            continue
        spaces = len(rest) - len(after)
        if spaces > 1 or "\t" in rest[:spaces]:
            issues.append("السطر {0}: مسافات زائدة بعد العلامة.".format(n))
        if line != line.rstrip():
            issues.append("السطر {0}: مسافات زائدة في نهاية السطر.".format(n))
    return issues


def normalize_bullets(text):
    """تطبيع القوائم النقطية وفق عقد الوحدة."""
    if not isinstance(text, str):
        raise BulletListCheckError("المدخل يجب أن يكون نصًا (str).")
    out = []
    for line in text.splitlines():
        line = line.rstrip()
        indent, marker, rest = _split_marker(line)
        if marker is None:
            out.append(line.replace("\t", "  "))
            continue
        indent = indent.replace("\t", "  ")
        after = rest.lstrip(" ").replace("\t", " ")
        after = " ".join(after.split())
        if after == "":
            continue
        out.append(indent + "- " + after)
    return "\n".join(out)
