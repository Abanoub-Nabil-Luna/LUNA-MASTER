# -*- coding: utf-8 -*-
"""تطبيق نتائج قبول الجهاز الحقيقي على سجل التدقيق الستين — بيد المستخدم فقط.

يقرأ تقارير JSON الناتجة عن سكريبتات القبول في artifacts/device-acceptance/
(مخططان: قائمة results من device_acceptance_60.py، وقاموس systems من
device_acceptance_12_13_27.py) ويرفع في سجل التدقيق:
  - runtime_connected=true للنظام الذي يظهر أحدث تقرير له status=passed
    (سياسة السجل: الربط يُتحقق منه على الجهاز المستهدف — وهذا هو الدليل).
  - verified=true فقط مع --raise-verified (قرار صريح بيد المالك).

قواعد الصدق:
  - failed أو skipped لا يرفعان شيئًا.
  - الأحدث فقط يُحتسب لكل نظام (بترتيب generated_at).
  - implementation_state لا يُمس إطلاقًا.
  - لا كتابة فوق ملف التدقيق الأصلي دون --write.

الاستخدام من جذر المستودع:
    python tools/apply_device_acceptance.py                  # عرض فقط
    python tools/apply_device_acceptance.py --write          # كتابة السجل المحدث
    python tools/apply_device_acceptance.py --write --raise-verified
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_AUDIT = ROOT / "data" / "catalogs" / "LOKY_SYSTEMS_60_AUDIT_AR.json"
DEFAULT_REPORTS = ROOT / "artifacts" / "device-acceptance"


def _extract_statuses(report: dict) -> dict:
    """يستخرج {رقم النظام: status} من أي مخطط تقرير معروف."""
    out: dict = {}
    results = report.get("results")
    if isinstance(results, list):
        for entry in results:
            if not isinstance(entry, dict):
                continue
            system = str(entry.get("system", "")).strip()
            status = str(entry.get("status", "")).strip()
            if system and status:
                out[system] = status
        return out
    systems = report.get("systems")
    if isinstance(systems, dict):
        for system, entry in systems.items():
            if isinstance(entry, dict):
                status = str(entry.get("status", "")).strip()
                if status:
                    out[str(system).strip()] = status
    return out


def collect_latest(reports_dir: Path) -> dict:
    """أحدث حالة لكل نظام عبر كل تقارير المجلد (ترتيب generated_at)."""
    latest: dict = {}  # system -> (generated_at, status)
    if not reports_dir.exists():
        return {}
    for path in sorted(reports_dir.glob("*.json")):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(report, dict):
            continue
        when = str(report.get("generated_at", ""))
        for system, status in _extract_statuses(report).items():
            prev = latest.get(system)
            if prev is None or when >= prev[0]:
                latest[system] = (when, status)
    return {system: pair[1] for system, pair in latest.items()}


def apply(audit_path: Path, reports_dir: Path, raise_verified: bool = False,
          write: bool = False) -> dict:
    statuses = collect_latest(reports_dir)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    systems = audit.get("systems")
    if not isinstance(systems, list):
        raise ValueError("ملف التدقيق بلا قائمة systems")
    summary: dict = {"passed": [], "not_passed": [], "raised_rc": [], "raise_verified": []}
    for s in systems:
        number = str(s.get("number", "")).strip()
        status = statuses.get(number)
        if status is None:
            continue
        if status != "passed":
            summary["not_passed"].append({"number": number, "status": status})
            continue
        summary["passed"].append(number)
        s["runtime_connected"] = True
        summary["raised_rc"].append(number)
        if raise_verified:
            s["verified"] = True
            summary["raise_verified"].append(number)
    if write:
        audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    return summary


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="تطبيق نتائج قبول الجهاز على سجل التدقيق")
    parser.add_argument("--audit", default=str(DEFAULT_AUDIT))
    parser.add_argument("--reports", default=str(DEFAULT_REPORTS))
    parser.add_argument("--raise-verified", action="store_true",
                        help="ارفع verified أيضًا (قرار صريح بيد المالك)")
    parser.add_argument("--write", action="store_true",
                        help="اكتب السجل المحدث (بدونه: عرض فقط)")
    args = parser.parse_args(argv)
    summary = apply(Path(args.audit), Path(args.reports),
                    raise_verified=args.raise_verified, write=args.write)
    print(json.dumps(summary, ensure_ascii=False))
    print("كُتب السجل." if args.write else "عرض فقط — أضف --write للكتابة.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
