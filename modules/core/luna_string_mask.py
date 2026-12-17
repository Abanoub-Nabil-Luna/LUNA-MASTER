"""luna_string_mask — إخفاء وتقنيع النصوص الحساسة.

أقنعة جزئية وكاملة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def mask_tail(value, visible=4, char="*"):
        "يخفي البداية ويُظهر الآخر."
        value = str(value)
        visible = int(visible)
        if visible < 0 or visible >= len(value) and value:
            raise ValueError("visible must be smaller than length")
        if not value:
                return ""
        return char * (len(value) - visible) + value[-visible:]


def mask_head(value, visible=4, char="*"):
        "يُظهر البداية ويخفي الآخر."
        value = str(value)
        visible = int(visible)
        if visible < 0 or visible >= len(value) and value:
                raise ValueError("visible must be smaller than length")
        if not value:
                return ""
        return value[:visible] + char * (len(value) - visible)


def mask_middle(value, edges=2, char="*"):
        "يُظهر الأطراف ويخفي الوسط."
        value = str(value)
        edges = int(edges)
        if len(value) <= edges * 2:
                raise ValueError("text too short for middle mask")
        return value[:edges] + char * (len(value) - edges * 2) + value[-edges:]


def mask_all(value, char="*"):
        "يخفي كل شيء بنفس الطول."
        return char * len(str(value))


def mask_email(address, visible_local=2):
        "يقنّع بريدًا إلكترونيًا."
        address = str(address)
        if "@" not in address:
                raise ValueError("not an email address")
        local, domain = address.rsplit("@", 1)
        shown = local[: max(0, int(visible_local))]
        return shown + "***@" + domain


def mask_phone(number, visible_tail=4):
        "يقنّع رقم هاتف مع إبقاء آخر أرقام."
        digits = "".join(ch for ch in str(number) if ch.isdigit())
        if len(digits) <= int(visible_tail):
                raise ValueError("too few digits to mask")
        hidden = len(digits) - int(visible_tail)
        return "*" * hidden + digits[-int(visible_tail):]


def mask_card(number, visible_tail=4):
        "يقنّع بطاقة بنمط #### ####."
        digits = "".join(ch for ch in str(number) if ch.isdigit())
        tail = digits[-int(visible_tail):]
        blocks = []
        for start in range(0, 12, 4):
                blocks.append("****")
        blocks.append(tail)
        return " ".join(blocks)


def unmask_preview(masked, original):
        "يتحقق أن القناع يطابق الأصل في الطول."
        if len(str(masked)) != len(str(original)):
                return False
        for m, o in zip(str(masked), str(original)):
                if m != "*" and m != o:
                        return False
        return True


__all__ = [
        "mask_tail", "mask_head", "mask_middle", "mask_all", "mask_email",
        "mask_phone", "mask_card", "unmask_preview",
]
