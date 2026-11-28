"""Chat-accessible, honest capability audit for LOKY.

This checks real local prerequisites and integration surfaces. It deliberately
never labels an external API, device permission, or model quality as tested
without actually making a consented test request.
"""
from __future__ import annotations
import importlib.util
import json
import os
import py_compile
from pathlib import Path
from typing import Any


def run_audit(project_dir: str | Path, capability_registry: Any, model_router: Any,
              architecture: Any = None, hub: Any = None) -> str:
    root = Path(project_dir).resolve()
    rows = []
    counts = {"pass": 0, "partial": 0, "setup": 0, "fail": 0}

    def add(name: str, state: str, detail: str):
        counts[state] = counts.get(state, 0) + 1
        rows.append((name, state, detail))

    # Python source syntax check: concrete and repeatable local test.
    py_files = [p for p in root.glob('*.py') if p.is_file()]
    syntax_errors = []
    for path in py_files:
        try:
            py_compile.compile(str(path), doraise=True)
        except Exception as exc:
            syntax_errors.append(f"{path.name}: {type(exc).__name__}")
    add("ترجمة ملفات Python", "pass" if not syntax_errors else "fail",
        f"{len(py_files)} ملفًا" if not syntax_errors else "؛ ".join(syntax_errors[:5]))

    # Project architecture and registered tool integrity.
    try:
        report = architecture.report() if architecture else ""
        add("الأنظمة المعمارية", "pass" if report else "partial",
            "تم توليد تقرير الأنظمة الـ11" if report else "لم يتوفر تقرير المعمارية")
    except Exception as exc:
        add("الأنظمة المعمارية", "fail", type(exc).__name__)
    try:
        report = hub.integrity_report() if hub else ""
        add("تسجيل الأدوات والوكلاء", "pass" if report else "partial",
            "تم فحص سجل التكامل" if report else "لم يتوفر تقرير التكامل")
    except Exception as exc:
        add("تسجيل الأدوات والوكلاء", "fail", type(exc).__name__)

    # Real package prerequisites for common file/voice/media workflows.
    package_groups = {
        "قراءة PDF": ["pypdf", "PyPDF2", "fitz"],
        "إنشاء PDF": ["reportlab"],
        "ملفات Office": ["docx", "openpyxl", "pptx"],
        "الصوت والتفريغ": ["sounddevice", "faster_whisper", "edge_tts"],
        "الصور": ["PIL"],
        "تحليل البيانات": ["numpy", "pandas", "matplotlib"],
    }
    for label, modules in package_groups.items():
        found = [m for m in modules if importlib.util.find_spec(m) is not None]
        state = "pass" if len(found) == len(modules) else ("partial" if found else "setup")
        add(label, state, "متاح: " + ", ".join(found) if found else "اعتماديات غير مثبتة")

    # Provider readiness is a configuration check, not a live API test.
    try:
        primary = model_router.provider
        key_ready = primary == "ollama" or bool(model_router.api_key())
        add(f"المزود الأساسي {primary}", "pass" if key_ready else "setup",
            "مفتاح/خدمة محلية مضبوطة؛ لم يُرسل طلب API تجريبي" if key_ready else "مفتاح المزود غير مضبوط")
        for provider in model_router.fallbacks:
            ready = provider == "ollama" or bool(os.getenv(model_router.KEY_ENVS.get(provider, ""), "").strip())
            add(f"المزود الاحتياطي {provider}", "pass" if ready else "setup",
                "إعداد الاتصال موجود؛ لم يُرسل طلب API تجريبي" if ready else f"اضبط {model_router.KEY_ENVS.get(provider, 'مفتاح المزود')}")
    except Exception as exc:
        add("توجيه النماذج", "fail", type(exc).__name__)

    # Registry status is intentionally reported as implementation metadata, not runtime proof.
    try:
        registry_rows = capability_registry.rows()
        ready = sum(1 for x in registry_rows if x.get("state") == "ready")
        partial = sum(1 for x in registry_rows if x.get("state") == "partial")
        setup = sum(1 for x in registry_rows if x.get("state") == "needs_setup")
        add("سجل القدرات", "pass", f"{len(registry_rows)} قدرة مسجلة: {ready} كاملة حسب السجل، {partial} جزئية، {setup} تحتاج إعدادًا؛ هذا ليس اختبارًا وظيفيًا لكل قدرة")
    except Exception as exc:
        add("سجل القدرات", "fail", type(exc).__name__)

    labels = {"pass": "سليم", "partial": "جزئي", "setup": "يحتاج إعداد", "fail": "فشل"}
    lines = ["تقرير فحص LOKY من داخل الشات", "ملاحظة: الفحص يختبر ما يمكن التحقق منه محليًا؛ لا يزعم اختبار كل API أو جهاز خارجي دون طلب فعلي.",
             f"النتيجة: {counts['pass']} سليم | {counts['partial']} جزئي | {counts['setup']} يحتاج إعداد | {counts['fail']} فشل", ""]
    for name, state, detail in rows:
        lines.append(f"• [{labels[state]}] {name}: {detail}")
    lines += ["", "للاختبار الوظيفي الكامل: شغّل كل أداة من أمرها داخل الشات، مع توفير مفاتيح API والأذونات المطلوبة."]
    return "\n".join(lines)
