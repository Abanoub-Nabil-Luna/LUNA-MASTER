"""بناء مصفوفة تتبع الميزات (Feature Traceability Matrix) لأجل LUNA-MASTER.

يقرأ الخريطة الموحدة (LOKY_UNIFIED_226_MAP_AR.json) وسجل الحالة
(CAPABILITY_STATUS_AR.json) ثم يجمع أدلة التنفيذ من الكود والاختبارات،
ويصدر تقريرًا JSON وملخصًا Markdown.

قاعدة صارمة: الحالة تُشتق من أدلة قابلة للفحص فقط (وجود ملف، ذِكر المعرّف
أو المفتاح في كود/اختبارات)، ولا تُصنّف أي ميزة "مكتملة" لمجرد وجود اسمها.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
UNIFIED = BASE / "data/catalogs/LOKY_UNIFIED_226_MAP_AR.json"
STATUS = BASE / "data/catalogs/CAPABILITY_STATUS_AR.json"
OUT_JSON = BASE / "docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json"
OUT_MD = BASE / "docs/reports/FEATURE_TRACEABILITY_MATRIX_SUMMARY_AR.md"

ALLOWED_STATES = {
    "verified_complete",
    "implemented_needs_device_test",
    "partial",
    "needs_setup",
    "specification_only",
    "blocked",
    "deprecated",
}

# الحالات الافتراضية للقدرات الـ77 كما في سجل الحالة، مع إعادة تسمية محافظة:
# "ready" تعني تنفيذًا في الكود، لكن التحقق الكامل يتطلب تشغيل GUI على Windows.
CAPABILITY_STATE_MAP = {
    "ready": "implemented_needs_device_test",
    "partial": "partial",
    "needs_setup": "needs_setup",
}

CODE_GLOBS = ["*.py", "modules/**/*.py", "modules/**/*.js", "luna_design/**/*.py", "packaging/**/*.py"]
TEST_GLOB = ["tests/**/*.py"]

# كلمات تدل على ميزة تحتاج عتادًا/إعدادًا خارجيًا حتى لو وُجد تنفيذ مرجعي.
NEEDS_SETUP_HINTS = ("كاميرا", "صوت", "wake word", "whisper", "ocr", "شاشة")


def load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


EXCLUDED_DIRS = {"node_modules", "__pycache__", ".venv", "venv", "dist"}


def _is_source_file(path: Path) -> bool:
    return path.is_file() and not (set(path.parts) & EXCLUDED_DIRS)


def repo_code_files():
    files = []
    for pattern in CODE_GLOBS:
        files.extend(BASE.glob(pattern))
    return sorted({f for f in files if _is_source_file(f)})


def repo_test_files():
    files = []
    for pattern in TEST_GLOB:
        files.extend(BASE.glob(pattern))
    return sorted({f for f in files if _is_source_file(f)})


def find_evidence(needles: list[str], files: list[Path]) -> tuple[list[str], list[str]]:
    """يعيد المسارات النسبية للملفات المطابقة ونوع التطابق في كل ملف."""
    hits: set[str] = set()
    kinds: dict[str, str] = {}
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for needle in needles:
            if needle and needle in text:
                rel = f.relative_to(BASE).as_posix()
                hits.add(rel)
                kinds[rel] = needle
                break
    return sorted(hits), [kinds[h] for h in sorted(hits)]


def derive_state(item: dict, code_hits: list[str], test_hits: list[str]) -> str:
    if item["source"] == "capability":
        state = CAPABILITY_STATE_MAP.get(item.get("state"), "partial")
        return state
    # مواصفات الكتالوگ الـ160: الترقية تتطلب دليلًا من الكود ودليلًا من الاختبارات معًا.
    name = item.get("name", "")
    if code_hits:
        if test_hits:
            return "implemented_needs_device_test"
        lowered = name.lower()
        if any(h in lowered for h in NEEDS_SETUP_HINTS):
            return "needs_setup"
        return "partial"
    return "specification_only"


def main(out_json: Path | None = None, out_md: Path | None = None) -> None:
    """بناء التقرير.

    out_json/out_md تسمح بتوليد التقرير في مكان مؤقت (للاختبار أو المعاينة)
    دون المس الملفات المتبَّعة في المستودع.
    """
    out_json = out_json or OUT_JSON
    out_md = out_md or OUT_MD
    unified = load_json(UNIFIED)
    status = load_json(STATUS)
    status_by_key = {f["key"]: f for f in status.get("features", [])}

    code_files = repo_code_files()
    test_files = repo_test_files()

    rows = []
    for item in unified["items"]:
        if item["source"] == "capability" and item["id"].startswith("CAP-"):
            key = item["id"].removeprefix("CAP-")
        else:
            key = item.get("key") or ""
        name = item.get("name", "")
        cap = status_by_key.get(key, {})
        needles = [str(key), name] if key else [name]
        if item["source"] != "capability":
            item_id = f"LOKY-{item['id'].split('-')[-1]}" if item["id"].startswith("LOKY-") else item["id"]
            needles = [item_id] + needles
        code_hits, code_needles = find_evidence(needles, code_files)
        test_hits, test_needles = find_evidence(needles, test_files)
        state = derive_state(item, code_hits, test_hits)
        rows.append(
            {
                "id": item["id"],
                "source": item["source"],
                "name": name,
                "group": item.get("group", ""),
                "systems": item.get("systems", []),
                "owner": item.get("owner", ""),
                "catalog_state": item.get("state"),
                "status": state,
                "evidence": {
                    "code_files": code_hits,
                    "code_matched_needle": code_needles,
                    "test_files": test_hits,
                    "test_matched_needle": test_needles,
                    "capability_label": cap.get("label"),
                },
                "verified_complete": state == "verified_complete",
                "gaps": [],
                "notes_ar": "",
            }
        )

    counts = Counter(r["status"] for r in rows)
    bad = counts.keys() - ALLOWED_STATES
    if bad:
        raise SystemExit(f"حالات غير مسموحة ظهرت: {bad}")

    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method_ar": (
            "حالة كل سجل مشتقة من أدلة: ملفات كود تحتوي المعرّف/المفتاح، واختبارات "
            "تحتويه، وحالة السجل في كتالوجات المصدر. لا تُعد الميزة مكتملة لمجرد "
            "وجود اسمها أو ملفها."
        ),
        "allowed_states_ar": {
            "verified_complete": "تنفيذ واختبار موثقان",
            "implemented_needs_device_test": "التنفيذ موجود ويحتاج اختبارًا حقيقيًا على الجهاز",
            "partial": "تنفيذ جزئي",
            "needs_setup": "يتطلب مفتاحًا أو مكتبة أو جهازًا خارجيًا",
            "specification_only": "مواصفة لم يتم تنفيذها",
            "blocked": "يوجد مانع حقيقي موضح",
            "deprecated": "أُوقفت بقرار موثق مع بديل",
        },
        "counts": dict(counts),
        "total": len(rows),
        "items": rows,
    }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# ملخص مصفوفة تتبع الميزات — LUNA-MASTER",
        "",
        f"تاريخ التوليد: {report['generated_at_utc']}",
        "",
        report["method_ar"],
        "",
        "## التوزيع الحالي",
        "",
        "| الحالة | العدد |",
        "|---|---|",
    ]
    for state in sorted(counts, key=counts.get, reverse=True):
        lines.append(f"| {state} | {counts[state]} |")
    try:
        json_ref = out_json.relative_to(BASE)
    except ValueError:
        json_ref = out_json  # external (e.g. temporary) output location
    lines += ["", f"الإجمالي: {len(rows)}", "", "## التفاصيل الكاملة", "", f"انظر `{json_ref}`."]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"wrote {OUT_JSON} ({len(rows)} items) and {OUT_MD}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="بناء مصفوفة تتبع الميزات")
    parser.add_argument("--out-json", type=Path, default=None,
                        help="مسار إخراج بديل لـ JSON (الافتراضي: الملف المتبَّع)")
    parser.add_argument("--out-md", type=Path, default=None,
                        help="مسار إخراج بديل لـ Markdown (الافتراضي: الملف المتبَّع)")
    args = parser.parse_args()
    main(out_json=args.out_json, out_md=args.out_md)
