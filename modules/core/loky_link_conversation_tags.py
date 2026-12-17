# -*- coding: utf-8 -*-
"""وسوم محادثات محلية — النظام #21 (محلي فقط).

وسوم مخصصة لكل محادثة بألوان محصورة، حد وسوم، بحث
بوسم، ودُمج مع إعادة تسمية. في الذاكرة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

ALLOWED_COLORS = ("red", "green", "blue", "orange", "purple")
MAX_TAGS_PER_CONV = 6
MAX_TAG_LEN = 24
MAX_CONVS = 5_000


class ConversationTagsError(ValueError):
    """خطأ تحقق في وسوم المحادثات."""


class ConversationTags:
    """وسوم لكل محادثة مع لون اختياري."""

    def __init__(self) -> None:
        self._tags: Dict[str, Dict[str, str]] = {}  # conv -> {tag: color}

    def _check_conv(self, conv_id: str) -> None:
        if not conv_id or len(conv_id) > 64:
            raise ConversationTagsError("معرّف محادثة غير صالح")
        if len(self._tags) >= MAX_CONVS and conv_id not in self._tags:
            raise ConversationTagsError("بلغ السجل حده الأقصى")

    def add(self, conv_id: str, tag: str, color: str = "") -> bool:
        """إضافة وسم: قص طول، لون معروف فقط، حد وسوم."""
        self._check_conv(conv_id)
        t = (tag or "").strip()
        if not t or len(t) > MAX_TAG_LEN:
            return False
        if color and color not in ALLOWED_COLORS:
            return False
        tags = self._tags.setdefault(conv_id, {})
        if len(tags) >= MAX_TAGS_PER_CONV and t not in tags:
            return False
        tags[t] = color or "blue"
        return True

    def remove(self, conv_id: str, tag: str) -> bool:
        """حذف وسم من محادثة."""
        tags = self._tags.get(conv_id)
        if not tags:
            return False
        return tags.pop((tag or "").strip(), None) is not None

    def tags_of(self, conv_id: str) -> List[str]:
        """وسوم محادثة بترتيب الإدراج."""
        return list(self._tags.get(conv_id, {}).keys())

    def color_of(self, conv_id: str, tag: str) -> Optional[str]:
        return self._tags.get(conv_id, {}).get((tag or "").strip())

    def rename(self, conv_id: str, old_tag: str, new_tag: str) -> bool:
        """إعادة تسمية وسم مع الحفاظ على اللون."""
        tags = self._tags.get(conv_id)
        if not tags:
            return False
        o = (old_tag or "").strip()
        n = (new_tag or "").strip()
        if o not in tags or not n or len(n) > MAX_TAG_LEN:
            return False
        if n in tags and n != o:
            return False
        color = tags.pop(o)
        tags[n] = color
        return True

    def convs_with_tag(self, tag: str) -> List[str]:
        """محادثات تحمل وسمًا معينًا."""
        t = (tag or "").strip()
        return [c for c, tags in self._tags.items() if t in tags]

    def forget_conv(self, conv_id: str) -> bool:
        """حذف كل وسوم محادثة."""
        return self._tags.pop(conv_id, None) is not None
