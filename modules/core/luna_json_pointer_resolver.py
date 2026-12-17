# -*- coding: utf-8 -*-
"""وحدة LUNA — فكّ مؤشرات JSON (luna_json_pointer_resolver).

تنفيذ نقي لمؤشرات JSON وفق RFC 6901: تحويل نص المؤشر إلى مسار رموز،
والتنقل داخل قواميس وقوائم متداخلة، مع هروب "~0" و"~1" للرموز التي
تحتوي التلدة أو الشرطة المائلة.

العقد:
- المؤشر نص يبدأ بـ "/" أو نص فارغ للجذر؛ الإضافة "-" غير مدعومة.
- الناتج حتمي: نفس المستند والمؤشر يعطيان نفس القيمة أو نفس الخطأ.
- مؤشر بلا شرطة بادئة أو رمز هروب تالف أو مفتاح غائب أو فهرس خارج
  النطاق يرفع PointerError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شبكة ولا ملفات.
"""

from typing import Any, List

__all__ = ["PointerError", "parse_pointer", "resolve_pointer", "pointer_exists", "escape_token", "unescape_token"]


class PointerError(ValueError):
    """خطأ مؤشرات JSON — الرسائل عربية للمستخدم."""


def escape_token(token: str) -> str:
    """يهرب التلدة بـ ~0 والشرطة المائلة بـ ~1 داخل رمز واحد.

    العقد: التطبيق مرتين قابل للعكس بـ unescape_token مرة واحدة فقط
    على رمز مفرد.
    """
    if not isinstance(token, str):
        raise PointerError("الرمز يجب أن يكون نصًا، ووصل: " + type(token).__name__)
    return token.replace("~", "~0").replace("/", "~1")


def unescape_token(token: str) -> str:
    """يفكّ الهروب: ~1 تصير / و~0 تصير ~ بالترتيب الصحيح.

    العقد: أي تسلسل ~ يليه محارف أخرى غير 0 أو 1 مرفوض.
    """
    if not isinstance(token, str):
        raise PointerError("الرمز يجب أن يكون نصًا، ووصل: " + type(token).__name__)
    out = []
    i = 0
    while i < len(token):
        ch = token[i]
        if ch == "~":
            if i + 1 >= len(token):
                raise PointerError("هروب تالف: تلدة في نهاية الرمز")
            nxt = token[i + 1]
            if nxt == "1":
                out.append("/")
            elif nxt == "0":
                out.append("~")
            else:
                raise PointerError("هروب تالف بعد التلدة: " + nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def parse_pointer(pointer: str) -> List[str]:
    """يحوّل نص المؤشر إلى قائمة رموز مفكوكة الهروب.

    أمثلة:
    - "" تعطي [] للجذر.
    - "/a/b/1" تعطي ["a", "b", "1"].
    - "/x~1y" تعطي ["x/y"].

    العقد: كل مؤشر غير فارغ يجب أن يبدأ بـ "/" وإلا رُفض.
    """
    if not isinstance(pointer, str):
        raise PointerError("المؤشر يجب أن يكون نصًا، ووصل: " + type(pointer).__name__)
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PointerError("المؤشر يجب أن يبدأ بشرطة مائلة، ووصل: " + pointer)
    return [unescape_token(part) for part in pointer.split("/")[1:]]


def resolve_pointer(document: Any, pointer: str) -> Any:
    """ينزل في المستند وفق المؤشر ويعيد القيمة.

    العقد: الرمز الرقمي على قائمة يجب أن يكون عددًا صحيحًا داخل النطاق؛
    والرمز غير الموجود في قاموس مرفوض؛ والرموز تُفكّ هروبها قبل الفحص.
    """
    tokens = parse_pointer(pointer)
    current = document
    for token in tokens:
        if isinstance(current, dict):
            if token not in current:
                raise PointerError("مفتاح غير موجود في المسار: " + token)
            current = current[token]
        elif isinstance(current, list):
            if token == "-":
                raise PointerError("إضافة العنصر الأخير (-) غير مدعومة")
            if not token.isdigit():
                raise PointerError("فهرس القائمة يجب أن يكون رقمًا، ووصل: " + token)
            index = int(token)
            if index >= len(current):
                raise PointerError("الفهرس خارج نطاق القائمة: " + token)
            current = current[index]
        else:
            raise PointerError("لا يمكن النزول داخل نوع: " + type(current).__name__)
    return current


def pointer_exists(document: Any, pointer: str) -> bool:
    """يفحص أن المؤشر صالح وقابل للحل في المستند.

    العقد: النتيجة True تعني أن resolve_pointer ينجح دون خطأ.
    """
    try:
        resolve_pointer(document, pointer)
        return True
    except PointerError:
        return False

