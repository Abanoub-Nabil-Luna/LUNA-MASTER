# -*- coding: utf-8 -*-
"""قبول الجهاز الشامل — الأنظمة غير المغطاة بسكريبتات القبول السابقة (27 نظامًا).

يكمّل scripts/device_acceptance_60.py (الأنظمة 4/8/11/60) و
scripts/device_acceptance_12_13_27.py: يفحص على هذا الجهاز أن سلسلة موديولات
كل نظام تُستورد فعلًا (عبر مسار الاستيراد الحقيقي للحزم، وبديل تحميل
مباشر من الملف)، ويسجّل الرموز المعروفة كأداة تشخيص لا كشرط نجاح.

معنى النتائج (صدق):
  passed  = استيراد كل موديولات النظام نجح على هذا الجهاز — دليل ربط تشغيلي،
            وليس اختبارًا وظيفيًا أو واجهة؛ راجع summary.manual_followups.
  failed  = موديول واحد على الأقل فشل استيراده (السبب نصّي في التفاصيل).
  skipped = نطاق النظام مدموج في نظام مستوعِب؛ قبوله عبر قبول المستوعِب.

مخطط التقرير يطابق device_acceptance_60.py فيقرأه tools/apply_device_acceptance.py
الذي لا يرفع أي حالة إلا لنتيجة passed فعلية من تقرير موجود على القرص.

الاستخدام من جذر المستودع:
    python scripts/device_acceptance_full.py                # تقرير في artifacts/device-acceptance/
    python scripts/device_acceptance_full.py --stdout       # + طباعة JSON كامل
    python scripts/device_acceptance_full.py --out-dir DIR  # مجلد تقرير بديل
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# مسارات تحقّق من وجودها على main قبل كتابة هذا السكريبت — أسماء الملفات كما في السجل.
MODULES: dict = {
    "1": [
        "modules/core/loky_agents.py",
        "modules/core/loky_agent_loop.py",
        "modules/core/loky_patch.py",
        "modules/core/luna_windows_sandbox.py",
        "modules/core/features/loky_sandbox_test_cycle.py",
    ],
    "2": [
        "modules/core/loky_cognition.py",
        "modules/core/veio_session_event_store.py",
        "modules/core/lok_model_router.py",
    ],
    "3": [
        "modules/core/luna_subagents.py",
        "modules/core/veio_background_jobs.py",
        "modules/core/veio_tool_registry.py",
    ],
    "5": [
        "modules/core/veio_session_event_store.py",
        "modules/core/loky_document_tools.py",
    ],
    "6": [
        "modules/core/luna_gate.py",
        "modules/foundation/outbound_guard.py",
    ],
    "7": [
        "modules/foundation/outbound_guard.py",
        "modules/core/veio_session_event_store.py",
    ],
    "9": [
        "modules/study/lok_audio_studio.py",
        "modules/study/loky_media_study_tools.py",
    ],
    "10": [
        "modules/core/veio_session_event_store.py",
        "modules/core/luna_gate.py",
    ],
    "16": [
        "modules/core/luna_forecasting.py",
        "modules/core/veio_background_jobs.py",
    ],
    "18": [
        "modules/core/loky_automation_planner.py",
        "modules/core/veio_background_jobs.py",
    ],
    "21": [
        "modules/core/loky_notification_center.py",
        "modules/core/luna_gate.py",
    ],
    "22": [
        "modules/core/loky_memory_plus.py",
        "modules/core/loky_archive_index.py",
    ],
    "24": [
        "modules/core/loky_error_log.py",
        "modules/core/veio_session_event_store.py",
    ],
    "25": [
        "modules/core/loky_plugin_signatures.py",
        "modules/core/loky_plugin_runtime.py",
    ],
    "26": [
        "modules/core/lok_model_router.py",
        "modules/core/loky_providers.py",
    ],
    "29": [
        "lok_ui_kit.py",
        "luna_design/tokens.py",
        "modules/ui/frost_surface_observer.py",
    ],
    "30": [
        "modules/core/loky_quality_lab.py",
    ],
    "39": [
        "modules/core/loky_decision_simulator.py",
    ],
    "49": [
        "modules/core/memory/loky_archive_index.py",
        "modules/foundation/local_protection.py",
        "modules/core/core_foundation/lok_capabilities.py",
    ],
    "52": [
        "modules/core/veio_tool_registry.py",
        "modules/core/luna_gate.py",
    ],
}

# أنظمة نطاقها مدموج في نظام مستوعِب (موثق في سجل التدقيق نفسه) — لا بروب مستقل.
MERGED_SCOPE: dict = {
    "20": "أُدمج نطاقه في مستوعبه الموثق في سجل التدقيق — القبول عبر قبول النظام المستوعِب.",
    "23": "أُدمج في النظام 39 (محاكي القرار) — القبول عبر قبول النظام 39.",
    "31": "أُدمج نطاقه في مستوعبه الموثق في سجل التدقيق — القبول عبر قبول النظام المستوعِب.",
    "33": "أُدمج نطاقه في مستوعبه الموثق في سجل التدقيق — القبول عبر قبول النظام المستوعِب.",
    "38": "أُدمج نطاقه في مستوعبه الموثق في سجل التدقيق — القبول عبر قبول النظام المستوعِب.",
    "44": "أُدمج نطاقه في مستوعبه الموثق في سجل التدقيق — القبول عبر قبول النظام المستوعِب.",
}

# رموز معروفة تُسجَّل تشخيصيًا فقط (وجودها/غيابها لا يغيّر حالة النجاح).
SYMBOL_HINTS: dict = {
    "modules/core/loky_document_tools.py": ["has_reparse_component"],
    "luna_design/tokens.py": ["relative_luminance", "contrast_ratio"],
    "modules/ui/frost_surface_observer.py": ["FrostSurfaceObserver"],
    "modules/foundation/outbound_guard.py": ["redact_outbound_secrets"],
    "modules/foundation/local_protection.py": ["WindowsDpapiProtector"],
    "modules/core/memory/loky_archive_index.py": ["ArchiveIndex", "hash_file"],
    "modules/core/core_foundation/lok_capabilities.py": ["CAPABILITIES"],
}


def _dotted(rel: str) -> str:
    return rel[:-3].replace("/", ".")


def probe_module(rel: str, root: Path, symbols: list | None = None) -> tuple[dict, bool]:
    """يستورد موديولًا واحدًا: أولًا بمسار الحزمة الحقيقي، ثم بتحميل مباشر من الملف."""
    symbols = symbols or []
    detail: dict = {"path": rel, "import": "ok", "via": "", "symbols": {}}
    errors: list = []
    mod = None
    dotted = _dotted(rel)
    try:
        mod = importlib.import_module(dotted)
        detail["via"] = "package"
    except Exception as exc1:
        errors.append(f"{dotted}: {type(exc1).__name__}: {exc1}")
        try:
            unique = "device_probe_" + re.sub(r"\W", "_", rel)
            spec = importlib.util.spec_from_file_location(unique, root / rel)
            if spec is None or spec.loader is None:
                raise ImportError(f"spec_from_file_location failed for {rel}")
            mod = importlib.util.module_from_spec(spec)
            sys.modules[unique] = mod
            spec.loader.exec_module(mod)
            detail["via"] = "file"
        except Exception as exc2:
            errors.append(f"file-load: {type(exc2).__name__}: {exc2}")
            detail["import"] = " | ".join(errors)
            return detail, False
    for sym in symbols:
        detail["symbols"][sym] = hasattr(mod, sym)
    return detail, True


def probe_system(number: str, modules: list, root: Path) -> dict:
    t0 = time.perf_counter()
    entries: list = []
    ok = True
    for rel in modules:
        d, ok_m = probe_module(rel, root, SYMBOL_HINTS.get(rel))
        entries.append(d)
        ok = ok and ok_m
    return {
        "system": number,
        "name": "",
        "status": "passed" if ok else "failed",
        "details": {"modules": entries},
        "seconds": round(time.perf_counter() - t0, 3),
    }


def build_report(modules: dict | None = None, merged: dict | None = None,
                 root: Path | None = None) -> dict:
    modules = MODULES if modules is None else modules
    merged = MERGED_SCOPE if merged is None else merged
    root = ROOT if root is None else root
    results: list = []
    for number in sorted(modules, key=int):
        results.append(probe_system(number, modules[number], root))
    for number in sorted(merged, key=int):
        results.append({
            "system": number,
            "name": "",
            "status": "skipped",
            "details": {"reason": "merged_scope", "note": merged[number]},
            "seconds": 0.0,
        })
    passed = sum(1 for r in results if r["status"] == "passed")
    failed = sum(1 for r in results if r["status"] == "failed")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "script": "scripts/device_acceptance_full.py",
        "meaning_ar": (
            "passed = استيراد سلسلة موديولات النظام كاملة على هذا الجهاز (دليل ربط تشغيلي)؛ "
            "ليس اختبارًا وظيفيًا أو واجهة — راجع summary.manual_followups. "
            "failed = فشل استيراد موديول واحد على الأقل. skipped = نطاق مدموج في مستوعِب."
        ),
        "results": results,
        "summary": {
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "manual_followups": [
                "python -m pytest tests/ -x -q — تشغيل حقيقي لكامل أطقم الاختبار على هذا الجهاز",
                "python scripts/device_acceptance_60.py — القبول الوظيفي للأنظمة 4/8/11/60",
                "python scripts/device_acceptance_12_13_27.py — القبول الوظيفي للأنظمة 12/13/27",
                "بنود GUI يدوية: إشعارات مركز الإشعارات (21) على Windows، سطح Frost (29) على نوافذ متعددة، مختبر الجودة (30) بحارس الأعطال، استوديو الصوت (9) باستخراج صوت فعلي",
                "python tools/apply_device_acceptance.py --write --raise-verified — بعد مراجعة التقارير",
            ],
        },
    }


def write_report(report: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"device-acceptance-full-{stamp}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="قبول الجهاز الشامل — الأنظمة غير المغطاة")
    parser.add_argument("--out-dir", default=str(ROOT / "artifacts" / "device-acceptance"))
    parser.add_argument("--stdout", action="store_true", help="اطبع JSON كامل أيضًا")
    args = parser.parse_args(argv)
    report = build_report()
    path = write_report(report, Path(args.out_dir))
    s = report["summary"]
    print("passed=%d failed=%d skipped=%d" % (s["passed"], s["failed"], s["skipped"]))
    print(path)
    if args.stdout:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
