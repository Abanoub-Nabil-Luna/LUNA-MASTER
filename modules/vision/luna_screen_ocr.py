# -*- coding: utf-8 -*-
"""Catalog feature: LOKY-087 (فهم الأخطاء من الصور).

تحويل لقطة شاشة تحتوي على رسالة خطأ إلى تقرير خطأ منظّم باستخدام OCR محلي.
المحرك المقترح RapidOCR (Apache-2.0) كاعتمادية اختيارية مع تحميل مؤجّل؛
المنطق التحليلي (تصنيف الأسطر واكتشاف نوع الخطأ وخطورة التقرير والاقتراح)
Python خالص مُختبَر — يعمل بدون تثبيت RapidOCR عبر حقن محرك وهمي.

قاعدة الصدق في هذا المحرك:
- بدون الحزمة الاختيارية: حالة unavailable_needs_setup مع دليل إعداد واضح
  — لا نتائج وهمية ولا ادعاء قراءة.
- الصور تبقى على الجهاز بالكامل: لا يخرج أي إطار صورة من الجهاز.
- الوحدة لا تنفذ أي إجراء نظام بنفسها: التقرير يُسلَّم لطبقة أعلى تقرر ماذا تفعل.

الإعداد الموثق (مرة واحدة):
1) python -m pip install rapidocr-onnxruntime  (قسم الرؤية في requirements-optional.txt)
2) اختياري: LUNA_OCR_MAX_LINES لتحديد أقصى عدد أسطر يُحلَّل (افتراضي 200).
"""
from __future__ import annotations

import os
import re

FEATURE_ID = "LOKY-087"
FEATURE_NAME = "فهم الأخطاء من الصور"

SETUP_GUIDE = [
    "1) python -m pip install -r requirements-optional.txt (قسم الرؤية: rapidocr-onnxruntime).",
    "2) اختياري: LUNA_OCR_MAX_LINES لضبط أقصى عدد أسطر تحليل (افتراضي 200).",
]

STATE_OK = "ok"
STATE_NEEDS_SETUP = "unavailable_needs_setup"
STATE_EMPTY = "error_no_text_detected"

ERROR_PATTERNS = [
    ("traceback_python", re.compile(r"traceback \(most recent call last\)", re.I)),
    ("exception_python", re.compile(r"\b(\w+(?:Error|Exception))\b(?::|$)")),
    ("http_status", re.compile(r"\b(?:4\d\d|5\d\d)\b\s*(?:error|bad request|forbidden|not found|server)?", re.I)),
    ("windows_dialog", re.compile(r"(?:خطأ|رسالة خطأ|error|failed|فشل)", re.I)),
    ("stack_frame", re.compile(r'(?:file "[^"]+", line \d+|at .+:\d+)', re.I)),
]

SEVERITY_KEYWORDS = {
    "high": ("fatal", "critical", "segmentation", "memoryerror", "out of memory", "access denied", "رفض الوصول", "انهيار", "نفاد الذاكرة"),
    "medium": ("error", "exception", "failed", "خطأ", "فشل", "تعذّر", "تعذر"),
    "low": ("warning", "deprecated", "تحذير", "مهجور"),
}

SUGGESTIONS = {
    "traceback_python": "اقرأ آخر إطارين في التتبع: السطر الأول يحدد الملف والسطر، والنوع في النهاية يحدد السبب.",
    "exception_python": "ابحث عن نوع الاستثناء في توثيق المكتبة المذكورة، وافحص القيم الممررة قبل سطر الرمي.",
    "windows_dialog": "انسخ نص الرسالة كاملًا وابحث عن رمز الخطأ إن وُجد؛ جرّب إعادة التشغيل قبل أي تعديل.",
    "http_status": "4xx تعني مشكلة في الطلب أو الصلاحيات، و5xx تعني مشكلة في الخدمة؛ راجع الـ status code بدقة.",
    "stack_frame": "انتقل إلى الملف والسطر المذكورين في الإطار الأخير قبل الرسالة.",
}


def deps_available(ocr_loader) -> dict:
    try:
        engine = ocr_loader()
        return {"rapidocr": engine is not None}
    except Exception:
        return {"rapidocr": False}


def classify_line(line: str) -> str:
    for kind, pattern in ERROR_PATTERNS:
        if pattern.search(line):
            return kind
    return "plain"


def line_severity(line: str) -> str:
    lowered = line.lower()
    for severity in ("high", "medium", "low"):
        if any(word in lowered for word in SEVERITY_KEYWORDS[severity]):
            return severity
    return "info"


def build_error_report(lines: list[str]) -> dict:
    cleaned = [str(line or "").strip() for line in lines if str(line or "").strip()]
    max_lines = int(os.environ.get("LUNA_OCR_MAX_LINES", "200") or 200)
    cleaned = cleaned[:max_lines]
    if not cleaned:
        return {"state": STATE_EMPTY, "findings": [], "summary_ar": "لم يُكتشف نص في الصورة."}
    findings = []
    for index, line in enumerate(cleaned):
        kind = classify_line(line)
        if kind == "plain":
            continue
        findings.append({
            "line_index": index,
            "text": line,
            "kind": kind,
            "severity": line_severity(line),
            "suggestion_ar": SUGGESTIONS.get(kind, ""),
        })
    severities = [f["severity"] for f in findings]
    if "high" in severities:
        overall = "high"
    elif severities:
        overall = "medium" if "medium" in severities else "low"
    else:
        overall = "info"
    kinds = sorted({f["kind"] for f in findings})
    return {
        "state": STATE_OK,
        "total_lines": len(cleaned),
        "findings": findings,
        "error_kinds": kinds,
        "overall_severity": overall,
        "summary_ar": (
            f"اكتُشف {len(findings)} مؤشر خطأ من {len(cleaned)} سطرًا؛ "
            f"أعلى خطورة: {overall}."
        ),
    }


def _first_text(item) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, (list, tuple)):
        for part in item:
            found = _first_text(part)
            if found:
                return found
    return ""


def extract_text(engine, image_path: str) -> list[str]:
    result = engine(str(image_path))
    lines = []
    for item in result or []:
        text = _first_text(item)
        if text:
            lines.append(text)
    return lines


def analyze_screenshot(ocr_loader, image_path: str) -> dict:
    try:
        engine = ocr_loader()
    except Exception as exc:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": f"تعذّر تحميل محرك OCR: {exc}",
        }
    if engine is None:
        return {
            "state": STATE_NEEDS_SETUP,
            "setup_guide": SETUP_GUIDE,
            "reason_ar": "RapidOCR غير مثبّت — التثبيت اختياري ومحلي بالكامل.",
        }
    report = build_error_report(extract_text(engine, image_path))
    report["feature_id"] = FEATURE_ID
    return report
