"""luna_xml_lite — محلل XML مبسط: عناصر، سمات، نص، تعليقات، CDATA.

يرجع شجرة عقد قواميس. لا يعالج مساحات الأسماء أو DTD.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class XmlError(ValueError):
    "خطأ تحليل XML برسالة موضعية."


def _tokenize(text):
    "يقسم النص إلى نص ووسوم وتعليقات وCDATA."
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        lt = text.find("<", i)
        if lt == -1:
            tokens.append(("text", text[i:]))
            break
        if lt > i:
            tokens.append(("text", text[i:lt]))
        if text.startswith("<!--", lt):
            end = text.find("-->", lt + 4)
            if end == -1:
                raise XmlError("unclosed comment at " + str(lt))
            tokens.append(("comment", text[lt + 4:end]))
            i = end + 3
            continue
        if text.startswith("<![CDATA[", lt):
            end = text.find("]]>", lt + 9)
            if end == -1:
                raise XmlError("unclosed CDATA at " + str(lt))
            tokens.append(("cdata", text[lt + 9:end]))
            i = end + 3
            continue
        if text.startswith("<?", lt):
            end = text.find("?>", lt + 2)
            if end == -1:
                raise XmlError("unclosed processing instruction at " + str(lt))
            tokens.append(("pi", text[lt + 2:end]))
            i = end + 2
            continue
        if text.startswith("<!", lt):
            end = text.find(">", lt + 2)
            if end == -1:
                raise XmlError("unclosed declaration at " + str(lt))
            tokens.append(("decl", text[lt + 2:end]))
            i = end + 1
            continue
        gt = text.find(">", lt + 1)
        if gt == -1:
            raise XmlError("unclosed tag at " + str(lt))
        tokens.append(("tag", text[lt + 1:gt]))
        i = gt + 1
    return tokens


def _parse_tag(body):
    "يفكك جسم وسم إلى (الاسم، السمات، هل إغلاق، هل ذاتي الإغلاق)."
    self_closing = body.endswith("/")
    if self_closing:
        body = body[:-1]
    closing = body.startswith("/")
    if closing:
        body = body[1:]
    body = body.strip()
    name = ""
    idx = 0
    while idx < len(body) and (body[idx].isalnum() or body[idx] in "_-:."):
        idx += 1
    name = body[:idx]
    if not name:
        raise XmlError("missing tag name in: " + body[:40])
    attrs = {}
    rest = body[idx:]
    i = 0
    n = len(rest)
    while i < n:
        while i < n and rest[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        eq = rest.find("=", i)
        if eq == -1:
            break
        key = rest[i:eq].strip()
        j = eq + 1
        while j < n and rest[j] in " \t":
            j += 1
        if j < n and rest[j] in ('"', "'"):
            quote = rest[j]
            end = rest.find(quote, j + 1)
            if end == -1:
                raise XmlError("unclosed attribute value in: " + body[:40])
            attrs[key] = rest[j + 1:end]
            i = end + 1
        else:
            k = j
            while k < n and rest[k] not in " \t":
                k += 1
            attrs[key] = rest[j:k]
            i = k
    return name, attrs, closing, self_closing


def parse_xml(text):
    "يحلل نص XML إلى شجرة عقد: {tag, attrs, children, text}."
    tokens = _tokenize(str(text or ""))
    root = {"tag": "#root", "attrs": {}, "children": [], "text": ""}
    stack = [root]
    for kind, body in tokens:
        if kind in ("text", "cdata"):
            if body:
                stack[-1]["text"] += body
            continue
        if kind in ("comment", "pi", "decl"):
            continue
        name, attrs, closing, self_closing = _parse_tag(body)
        if closing:
            if len(stack) == 1:
                raise XmlError("unexpected closing tag: " + name)
            if stack[-1]["tag"] != name:
                raise XmlError("mismatched closing tag: " + name + " vs " + stack[-1]["tag"])
            stack.pop()
            continue
        node = {"tag": name, "attrs": attrs, "children": [], "text": ""}
        stack[-1]["children"].append(node)
        if not self_closing:
            stack.append(node)
    if len(stack) > 1:
        raise XmlError("unclosed tag: " + stack[-1]["tag"])
    return root


def find_all(node, tag):
    "يجمع كل العقد باسم معين بحثًا عميقًا."
    out = []
    for child in node.get("children", []):
        if child["tag"] == tag:
            out.append(child)
        out.extend(find_all(child, tag))
    return out


def find_first(node, tag):
    "أول عقدة باسم أو None."
    found = find_all(node, tag)
    return found[0] if found else None


def text_of(node):
    "نص العقدة مجمّعًا (نصها فقط)."
    return (node.get("text") or "").strip()


def deep_text(node):
    "نص العقدة وأبنائها بالترتيب."
    parts = [node.get("text") or ""]
    for child in node.get("children", []):
        parts.append(deep_text(child))
    return " ".join(p.split() for p in [" ".join(parts)])[0:0] or " ".join(" ".join(parts).split())


def attr(node, name, default=None):
    "قيمة سمة أو الافتراضي."
    return node.get("attrs", {}).get(name, default)


def to_xml(node, indent=0):
    "يرندر شجرة عقد إلى نص XML مبسط (بدون تعليقات)."
    pad = "  " * indent
    if node.get("tag") == "#root":
        return "".join(to_xml(child, indent) for child in node["children"])
    attrs = "".join(" " + k + '="' + v + '"' for k, v in node["attrs"].items())
    children = node["children"]
    text = node["text"].strip()
    if not children and not text:
        return pad + "<" + node["tag"] + attrs + "/>\n"
    inner = text
    inner_xml = ""
    if children:
        inner_xml = "".join(to_xml(child, indent + 1) for child in children)
        return pad + "<" + node["tag"] + attrs + ">\n" + (pad + "  " + text + "\n" if text else "") + inner_xml + pad + "</" + node["tag"] + ">\n"
    return pad + "<" + node["tag"] + attrs + ">" + text + "</" + node["tag"] + ">\n"


__all__ = ["XmlError", "parse_xml", "find_all", "find_first", "text_of", "deep_text", "attr", "to_xml"]
