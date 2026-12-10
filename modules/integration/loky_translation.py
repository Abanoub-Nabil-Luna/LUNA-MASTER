"""Catalog features: LOKY-052 (المترجم الفوري الشامل) + LOKY-116 (فهم المعاني
متعدد اللغات).

ترجمة عصبية offline بالكامل عبر Argos Translate (MIT) باعتمادية اختيارية
وتحميل مؤجل. حزم اللغات تُنزَّل يدويًا مرة واحدة وتعمل بعد ذلك بلا شبكة.
منطق الاتجاهات والمسرد وأسطر النص Python خالص مُختبَر — يعمل بدون الحزمة.

قاعدة الصدق: بلا الحزمة أو حزمة اللغة = unavailable_needs_setup مع دليل
إعداد واضح — لا ترجمة وهمية ولا ادعاء فهم. لا يخرج أي نص من الجهاز عبر
هذا المحرك.
"""
from __future__ import annotations

import os

FEATURE_ID = "LOKY-052"
FEATURE_IDS = ["LOKY-052", "LOKY-116"]
FEATURE_NAME = "الترجمة offline متعددة اللغات"

SEPARATORS = ("→", "->", "|", ">")

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم الترجمة: argostranslate).",
    "2) نزّل حزم اللغات يدويًا مرة واحدة: python -m argospm install translate-en_ar (مثال).",
    "3) بعد التنزيل يعمل المحرك offline تمامًا — لا مفتاح ولا شبكة.",
]


def normalize_lang_code(code):
    """ar-EG تعني ar: Argos يستخدم رموز لغات من حرفين — يعيد None للفارغ."""
    code = str(code or "").strip().lower()
    if not code:
        return None
    return code.split("-")[0]


def parse_direction(direction):
    """تحليل اتجاه مثل en→ar أو en|ar — يعيد None للصيغ غير المفهومة."""
    direction = str(direction or "").strip()
    for sep in SEPARATORS:
        if sep in direction:
            src = normalize_lang_code(direction.partition(sep)[0])
            tgt = normalize_lang_code(direction.rpartition(sep)[2])
            if src and tgt:
                return {"source": src, "target": tgt}
            return None
    return None


def _load_argos():
    """تحميل مؤجل لـ argostranslate — يعيد None إذا لم تكن الحزمة مثبتة."""
    try:
        import argostranslate.translate  # type: ignore
        return argostranslate.translate
    except Exception:
        return None


def deps_available(argos_loader=None) -> dict:
    loader = argos_loader or _load_argos
    try:
        return {"argos": loader() is not None}
    except Exception:
        return {"argos": False}


def apply_glossary(text, glossary) -> dict:
    """تطبيق مسرد مصطلحات بشكل حتمي (الأطول أولًا) — لثبات المصطلحات (LOKY-116)."""
    applied = []
    result = str(text or "")
    for term in sorted((glossary or {}), key=len, reverse=True):
        replacement = glossary[term]
        if term and term in result:
            count = result.count(term)
            result = result.replace(term, replacement)
            applied.append({"term": term, "replacement": replacement, "count": count})
    return {"text": result, "applied": applied}


def translate_text(text, source, target, *, translator=None, env=None) -> dict:
    """ترجمة نص واحد بحالة صادقة — بلا حزمة/حزمة لغة = unavailable_needs_setup."""
    env = dict(os.environ if env is None else env)
    src = normalize_lang_code(source)
    tgt = normalize_lang_code(target)
    if not src or not tgt:
        return {"status": "error_invalid_direction", "feature": FEATURE_ID}
    if src == tgt:
        return {"status": "ok", "feature": FEATURE_ID, "engine": "identity", "text": str(text or "")}
    module = translator if translator is not None else _load_argos()
    if module is not None and not hasattr(module, 'translate'):
        module = module()
    if module is None:
        return {
            "status": "unavailable_needs_setup",
            "feature": FEATURE_ID,
            "setup": SETUP_GUIDE,
        }
    try:
        result = module.translate(str(text or ""), src, tgt)
    except Exception as exc:  # noqa: BLE001 — قد تكون حزمة اللغة غير مثبتة
        return {
            "status": "error_translation_failed",
            "feature": FEATURE_ID,
            "error": str(exc),
            "hint": "تأكد من تنزيل حزمة اللغة " + src + "_" + tgt + " يدويًا.",
        }
    return {"status": "ok", "feature": FEATURE_ID, "engine": "argos", "source": src, "target": tgt, "text": result}


def translate_lines(text, source, target, *, translator=None, env=None) -> dict:
    """ترجمة أسطر متعددة مع الحفاظ على البنية — الأسطر الفارغة تُمرَّر كما هي."""
    lines = str(text or "").split("\n")
    out = []
    ok = True
    for line in lines:
        if not line.strip():
            out.append(line)
            continue
        result = translate_text(line, source, target, translator=translator, env=env)
        if result["status"] == "ok":
            out.append(result["text"])
        else:
            ok = False
            out.append(line)
    return {
        "status": "ok" if ok else "partial_failure",
        "feature": FEATURE_ID,
        "lines": out,
    }


__all__ = [
    "FEATURE_ID",
    "FEATURE_IDS",
    "FEATURE_NAME",
    "SEPARATORS",
    "SETUP_GUIDE",
    "apply_glossary",
    "deps_available",
    "normalize_lang_code",
    "parse_direction",
    "translate_lines",
    "translate_text",
]
