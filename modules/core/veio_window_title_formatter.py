# -*- coding: utf-8 -*-
"""مصيّر عنوان النافذة (S-ADJ) — أجزاء بترتيب واقتطاع حتمي.

عنوان النافذة يكشف الحالة؛ هذا المصيّر يجمع أجزاء (تطبيق،
مستند، مشروع، علامة تعديل) بترتيب معلن، يسقط الغائب، يعلّم
غير المحفوظ بـ *، ويقتطع بحد معلن بعلامة … — بلا ساعة ولا I/O.

العقد:
- الترتيب: {مستند}* — {مشروع} — {تطبيق} (الفواصل « — »).
- غير المحفوظ: * قبل اسم المستند؛ مستند غائب ⇒ لا نجمة.
- الاقتطاع: حد كلي (افتراضي 70) — يُسقط الأجزاء الوسطى أولًا
  عند التجاوز ثم يقتطع بعلامة … (الحد يشمل العلامة).
- أجزاء غير نصية ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["WindowTitleFormatter", "TitleError", "DEFAULT_MAX", "ELLIPSIS"]


DEFAULT_MAX = 70
ELLIPSIS = "…"


class TitleError(ValueError):
    """جزء عنوان تالف — رسائل عربية."""


class WindowTitleFormatter:
    """مصيّر عنوان نافذة — حتمي."""

    def __init__(self, app_name: object = "VEIO", max_length: object = DEFAULT_MAX) -> None:
        if not isinstance(app_name, str) or not app_name.strip():
            raise TitleError(f"اسم التطبيق مطلوب: {app_name!r}")
        if not isinstance(max_length, int) or isinstance(max_length, bool) \
                or not (20 <= max_length <= 200):
            raise TitleError(f"الحد بين 20 و200: {max_length!r}")
        self._app = app_name.strip()
        self._max = max_length

    def format(self, document: object = None, project: object = None,
               dirty: object = False) -> "dict":
        """يبني العنوان: أجزاء بترتيب، نجمة تعديل، اقتطاع حتمي."""
        if not isinstance(dirty, bool):
            raise TitleError(f"dirty منطقي: {dirty!r}")
        parts: "list" = []
        if document is not None:
            if not isinstance(document, str):
                raise TitleError(f"المستند نص أو None: {document!r}")
            if document.strip():
                parts.append(("*" + document.strip()) if dirty else document.strip())
        if project is not None:
            if not isinstance(project, str):
                raise TitleError(f"المشروع نص أو None: {project!r}")
            if project.strip():
                parts.append(project.strip())
        parts.append(self._app)
        title = " — ".join(parts)
        truncated = False
        if len(title) > self._max:
            keep_parts = parts[:]
            # إسقاط الأجزاء الوسطى (المشروع) أولًا — المستند والتطبيق يبقيان
            while len(" — ".join(keep_parts)) > self._max and len(keep_parts) > 2:
                keep_parts.pop(1)
            title = " — ".join(keep_parts)
            if len(title) > self._max:
                keep = self._max - len(ELLIPSIS)
                title = title[:keep].rstrip() + ELLIPSIS
            truncated = True
        return {"title": title, "truncated": truncated, "length": len(title)}

    @property
    def max_length(self) -> int:
        return self._max
