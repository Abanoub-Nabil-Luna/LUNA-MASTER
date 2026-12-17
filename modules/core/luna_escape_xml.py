"""luna_escape_xml — ترميز XML وCDATA.

خمسة محارف محظورة فقط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

XML_ENTITIES = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&apos;",
}

ILLEGAL = set("\x00\x01\x02\x03\x04\x05\x06\x07\x08\x0b\x0c\x0e\x0f")


def escape_xml(text):
        "يرمّز محارف XML الخمسة."
        out = str(text)
        for char, entity in XML_ENTITIES.items():
                out = out.replace(char, entity)
        return out


def unescape_xml(text):
        "يفك الكيانات الخمسة."
        out = str(text)
        for char, entity in XML_ENTITIES.items():
                out = out.replace(entity, char)
        return out


def clean_illegal(text):
        "يحذف محارف التحكم غير القانونية."
        return "".join(ch for ch in str(text) if ch not in ILLEGAL)


def cdata_wrap(text):
        "يغلف في CDATA مع حماية التداخل."
        body = str(text).replace("]]>", "]]]]><![CDATA[>")
        return "<![CDATA[" + body + "]]>"


def tag(name, content, **attrs):
        "يبني وسمًا بسيطًا."
        parts = [str(name)]
        for key, value in attrs.items():
                parts.append(str(key).rstrip("_") + '="' + escape_xml(value) + '"')
        inner = escape_xml(content)
        return "<" + " ".join(parts) + ">" + inner + "</" + str(name) + ">"


def is_well_formed_simple(text):
        "فحص توازن وسوم بسيط."
        stack = []
        index = 0
        text = str(text)
        while index < len(text):
                if text.startswith("</", index):
                        end = text.find(">", index)
                        if end == -1:
                                return False
                        name = text[index + 2:end].strip()
                        if not stack or stack[-1] != name:
                                return False
                        stack.pop()
                        index = end + 1
                elif text.startswith("<", index):
                        end = text.find(">", index)
                        if end == -1:
                                return False
                        name = text[index + 1:end].strip().rstrip("/")
                        if name:
                                stack.append(name)
                        index = end + 1
                else:
                        index += 1
        return not stack


__all__ = [
        "escape_xml", "unescape_xml", "clean_illegal", "cdata_wrap",
        "tag", "is_well_formed_simple",
]
