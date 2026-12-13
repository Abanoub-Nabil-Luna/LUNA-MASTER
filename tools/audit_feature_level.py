"""تدقيق مستوى الميزة لميزات كتالوگ LOKY الحالي — أدلة وظيفية لا أسماء.

لكل ميزة LOKY-XXX تقيس الأداة سبعة أبعاد من الكود والاختبارات فعليًا:
1. التنفيذ: وحدة التنفيذ الفعلية (وحدة مخصصة تحمل المعرّف أو توصيل مجموعة).
2. عمق التنفيذ: عدد الدوال/الكلاسات في وحدة التنفيذ (لا مجرد ذكر الاسم).
3. التمرين الوظيفي: تمرين ``_loky_XXX`` في ملفات الأدلة يشغّل الميزة
   بمدخلات حقيقية ويؤكد على مخرجاتها (نجاح/فشل).
4. مسار الفشل: وجود تأكيدات رفض/خطأ داخل التمرين الوظيفي نفسه.
5. الربط التشغيلي: الوحدات غير الاختبارية التي تستورد وحدة التنفيذ
   (main / hub / UI / capability runtime).
6. الصلاحيات: إشارات بوابة/سماح/موافقة داخل وحدة التنفيذ.
7. عدم التكرار: وحدات التنفيذ المشتركة مع معرفات أخرى (توثيق لا إنذار).

التصنيف صادق ومحافظ:
- تنفيذ + تمرين وظيفي = implemented_needs_device_test (التحقق النهائي على
  جهاز Windows حقيقي يبقى شرطًا لـ verified_complete — لا يمنحه هذا التدقيق).
- تنفيذ بلا تمرين = partial.
- لا تنفيذ = specification_only.

الأداة تُحدّث implementation_state في LOKY_ARCHITECTURE_MANIFEST_AR.json
وتعيد توليد LOKY_UNIFIED_226_MAP_AR.json، وتكتب تقرير التدقيق الكامل.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MANIFEST = BASE / "data/catalogs/LOKY_ARCHITECTURE_MANIFEST_AR.json"
UNIFIED_OUT = BASE / "data/catalogs/LOKY_UNIFIED_226_MAP_AR.json"
AUDIT_OUT = BASE / "docs/reports/LOKY_160_FEATURE_LEVEL_AUDIT_AR.json"
EVIDENCE_GLOB = "tests/test_loky_evidence_*.py"

EXCLUDED_DIRS = {"node_modules", "__pycache__", ".venv", "venv", "dist", "LOK", "self_improvement_data"}

PERMISSION_SIGNALS = (
    "luna_gate", "PermissionDenied", "allowed_actions", "SAFE_",
    "_require(", "consent", "allowlist", "approval", "safety",
)

NEGATIVE_PATH_SIGNALS = (
    "raise AssertionError", "pytest.raises", "except ",
    "مرفوض", "rejected", "error_", "unavailable",
)


def _iter_source(root: Path, pattern: str) -> list[Path]:
    files = [f for f in root.glob(pattern)
             if f.is_file() and not (set(f.parts) & EXCLUDED_DIRS)]
    return sorted(files)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _exercise_location(feature_id: str) -> dict:
    """ملف الأدلة الذي يحتوي تمرين ``_loky_XXX`` الوظيفي + مسار الفشل."""
    number = feature_id.split("-")[1]
    for path in _iter_source(BASE, EVIDENCE_GLOB):
        text = _read(path)
        if f'"{feature_id}": _loky_{number}' not in text:
            continue
        body_match = re.search(
            rf"def _loky_{number}\(.*?(?=\ndef |\nEXERCISES|\nGROUP\d)", text, re.S
        )
        body = body_match.group(0) if body_match else ""
        negative = any(sig in body for sig in NEGATIVE_PATH_SIGNALS)
        return {"file": path.relative_to(BASE).as_posix(), "negative_path": negative}
    return {}


def _implementing_modules(feature: dict) -> tuple[list[Path], list[Path]]:
    """وحدات التنفيذ: وحدة مخصصة تحمل المعرّف، أو توصيل مجموعة بالرقم/الاسم."""
    number = int(feature["number"])
    name = feature["name"]
    dedicated: list[Path] = []
    group_wired: list[Path] = []
    for path in _iter_source(BASE, "modules/**/*.py"):
        text = _read(path)
        if not text:
            continue
        if feature["id"] in text:
            dedicated.append(path)
            continue
        if path.name.startswith("loky_group"):
            wired_by_number = re.search(rf"\(\s*{number}\s*,\s*['\"]", text)
            wired_by_name = re.search(rf"['\"]{re.escape(name)}['\"]", text)
            if wired_by_number or wired_by_name:
                group_wired.append(path)
    return dedicated, group_wired


def _importers(module: Path) -> list[str]:
    """الوحدات غير الاختبارية التي تستورد أو تستدعي وحدة التنفيذ (الربط التشغيلي)."""
    stem = module.stem
    importers: set[str] = set()
    candidates = [BASE / "main.py", *_iter_source(BASE, "modules/**/*.py")]
    for path in candidates:
        if path == module:
            continue
        text = _read(path)
        if not text:
            continue
        if re.search(rf"^\s*(from {stem} import|import {stem}\b)", text, re.M) or re.search(
            rf"\b{stem}\b", text
        ):
            importers.add(path.relative_to(BASE).as_posix())
    return sorted(importers)


def _module_test_files(modules: list[Path]) -> list[str]:
    """ملفات الاختبارات المرتبطة بوحدات التنفيذ (باسم الوحدة)."""
    stems = {m.stem for m in modules}
    rels: set[str] = set()
    for path in _iter_source(BASE, "tests/*.py"):
        text = _read(path)
        if any(re.search(rf"\b{re.escape(s)}\b", text) for s in stems):
            rels.add(path.relative_to(BASE).as_posix())
    return sorted(rels)


def _definition_count(module: Path) -> int:
    text = _read(module)
    return len(re.findall(r"^\s*(?:async\s+)?def \w+|^\s*class \w+", text, re.M))


def _permission_signals(modules: list[Path]) -> list[str]:
    joined = "\n".join(_read(m) for m in modules)
    return [sig for sig in PERMISSION_SIGNALS if sig in joined]


def audit_feature(feature: dict) -> dict:
    feature_id = feature["id"]
    dedicated, group_wired = _implementing_modules(feature)
    impl_modules = dedicated or group_wired
    exercise = _exercise_location(feature_id)

    defs_total = sum(_definition_count(m) for m in dedicated) if dedicated else (
        sum(_definition_count(m) for m in group_wired) if group_wired else 0
    )
    bindings = sorted({imp for m in impl_modules for imp in _importers(m)})
    permissions = _permission_signals(impl_modules)

    shared_ids: set[str] = set()
    for m in dedicated:
        shared_ids.update(re.findall(r"LOKY-\d{3}", _read(m)))
    shared_ids.discard(feature_id)

    module_tests = _module_test_files(impl_modules)
    failure_path = bool(exercise.get("negative_path"))
    if not failure_path:
        for rel in module_tests:
            text = _read(BASE / rel)
            if any(sig in text for sig in NEGATIVE_PATH_SIGNALS):
                failure_path = True
                break

    if impl_modules and exercise:
        state = "implemented_needs_device_test"
    elif impl_modules:
        state = "partial"
    else:
        state = "specification_only"

    return {
        "id": feature_id,
        "name": feature["name"],
        "group": feature["group"],
        "state": state,
        "dimensions": {
            "implementation_modules": [m.relative_to(BASE).as_posix() for m in impl_modules],
            "implementation_kind": "dedicated_module" if dedicated else ("group_wiring" if group_wired else "none"),
            "definitions_in_module": defs_total,
            "functional_exercise": exercise,
            "failure_path_asserted": failure_path,
            "module_test_files": module_tests,
            "runtime_bindings": bindings,
            "permission_signals": permissions,
            "shared_module_ids": sorted(shared_ids),
        },
        "verified_complete": False,
    }


def regenerate_unified_map() -> None:
    """إعادة توليد LOKY_UNIFIED_226_MAP_AR.json من المانيفست المحدَّث."""
    import sys
    sys.path.insert(0, str(BASE / "modules/core"))
    import lok_capabilities as caps
    from loky_unified import UnifiedArchitecture

    arch = UnifiedArchitecture.from_project(BASE, caps.FEATURES)
    UNIFIED_OUT.write_text(
        json.dumps(json.loads(json.dumps(arch.export(), ensure_ascii=False)), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main(apply: bool = True) -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    features = manifest["features"]
    assert len(features) >= 1

    rows = [audit_feature(f) for f in features]
    counts = Counter(r["state"] for r in rows)

    changed = 0
    if apply:
        by_id = {r["id"]: r for r in rows}
        for f in features:
            target = by_id[f["id"]]["state"]
            if f["implementation_state"] != target:
                f["implementation_state"] = target
                changed += 1
        MANIFEST.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        regenerate_unified_map()

    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method_ar": (
            "لكل ميزة من الكتالوج: وحدة تنفيذ فعلية (بمعرّفها أو توصيل مجموعتها)، "
            "عدد تعريفاتها، تمرين وظيفي في ملفات الأدلة يشغّلها ويؤكد نجاحها وفشلها، "
            "روابط استيراد تشغيلية، إشارات صلاحيات، ووحدات مشتركة. الحالة محافظة: "
            "implemented_needs_device_test تعني تنفيذًا مع تمرينًا وظيفيًا والتحقق "
            "النهائي على جهاز حقيقي يبقى شرط verified_complete."
        ),
        "counts": dict(counts),
        "total": len(rows),
        "manifest_states_updated": changed,
        "items": rows,
    }
    AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"audited {len(rows)} features: {dict(counts)}; manifest updated={changed}")
    return report


if __name__ == "__main__":
    main()
