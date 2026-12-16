# -*- coding: utf-8 -*-
"""قبول الجهاز الحقيقي للأنظمة 12/13/27 — يُشغَّل على Windows بيد المستخدم فقط.

يكمل scripts/device_acceptance_60.py (الأنظمة 4/8/11/60) بأدلة تشغيل حقيقية:
  #12 ذكاء العتاد  — قراءات حية CPU/ذاكرة/قرص عبر LunaSystemDiagnostics، وقراءات
      الحرارة إن وفرها الجهاز (كثير من أجهزة Windows لا تعرضها عبر psutil —
      يوثَّق الغياب بوصفه قيد منصة لا فشلًا، كما يقول سجل التدقيق نفسه).
  #13 ذكاء الشبكة — حالة الواجهات (قراءة فقط: أسماء/حالة/عدادات — بلا عناوين
      IP ولا MAC بتصميم الوحدة) ومسبار TCP واحد خلف موافقة الشبكة.
  #27 رؤية الحاسوب — التحقق من بوابات الكاميرا في الكود (مهارة
      camera_recognition + وضع الخصوصية الخاص + إيقاف الطوارئ) ثم قائمة قبول
      يدوية للتشغيل الحي داخل التطبيق — لا يفتح السكريبت الكاميرا بنفسه.

استخدام:
  python scripts/device_acceptance_12_13_27.py
  python scripts/device_acceptance_12_13_27.py --systems 12,13 --skip-probe
  python scripts/device_acceptance_12_13_27.py --output artifacts/device-acceptance
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "modules" / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from luna_system_diagnostics import LunaSystemDiagnostics  # noqa: E402

try:
    from lok_capabilities import CAPABILITIES  # noqa: E402
except Exception:  # pragma: no cover - بيئة ناقصة
    CAPABILITIES = None

MAIN_PY = ROOT / "main.py"
_FORBIDDEN_INTERFACE_KEYS = ("ip", "ipv4", "ipv6", "mac", "addr", "address")

_CHECKS = {}


def check(system: str, name: str):
    def deco(fn):
        _CHECKS[str(system)] = (name, fn)
        return fn
    return deco


def _diagnostics() -> LunaSystemDiagnostics:
    """نقطة حقن للاختبارات — التشغيل الحقيقي يبني الوحدة الحقيقية."""
    return LunaSystemDiagnostics(ROOT)


def _capabilities():
    if CAPABILITIES is None:
        raise RuntimeError("lok_capabilities غير متاح في هذه البيئة")
    return CAPABILITIES


@check("12", "ذكاء العتاد: قراءات حية للموارد، والحرارة إن وفرها الجهاز")
def s12_hardware_readings() -> dict:
    health = _diagnostics().system_health()
    if not health.get("available"):
        return {"status": "blocked",
                "evidence": {"reason": health.get("reason", "unavailable")},
                "note": "psutil غير متاح أو فشل القياس على هذه البيئة."}
    memory = health.get("memory") or {}
    readings_ok = isinstance(health.get("cpu_percent"), (int, float)) \
        and isinstance(memory.get("percent"), (int, float))
    temperature = health.get("temperature") or {}
    evidence = {
        "platform": health.get("platform"),
        "cpu_percent": health.get("cpu_percent"),
        "cpu_logical_cores": health.get("cpu_logical_cores"),
        "memory_percent": memory.get("percent"),
        "swap_percent": (health.get("swap") or {}).get("percent"),
        "system_drive_percent": (health.get("system_drive") or {}).get("percent"),
        "uptime_seconds": health.get("uptime_seconds"),
        "temperature": temperature,
    }
    note = ""
    if not temperature.get("available"):
        note = "المنصة لا تعرض مستشعرات حرارة عبر psutil — قيد موثق في سجل التدقيق لا فشل."
    return {"status": "passed" if readings_ok else "failed",
            "evidence": evidence, "note": note}


@check("13", "ذكاء الشبكة: واجهات قراءة فقط (بلا IP/MAC) ومسبار TCP واحد")
def s13_network_readonly(skip_probe: bool = False) -> dict:
    diag = _diagnostics()
    net = diag.network_interfaces()
    if not net.get("available"):
        return {"status": "blocked", "evidence": net,
                "note": "تعذر جمع الواجهات على هذه البيئة."}
    rows = net.get("interfaces") or []
    leaked = []
    for row in rows:
        for key in _FORBIDDEN_INTERFACE_KEYS:
            if key in row:
                leaked.append(str(row.get("name", "?")) + ":" + key)
    up_count = sum(1 for row in rows if row.get("is_up"))
    evidence = {
        "interfaces_count": len(rows),
        "up_count": up_count,
        "privacy_note": net.get("privacy_note"),
        "no_ip_or_mac_keys": not leaked,
    }
    if leaked:
        return {"status": "failed",
                "evidence": dict(evidence, leaked=leaked[:10]),
                "note": "عُثر على مفاتيح عناوين — خرق لعقد الخصوصية."}
    probe_evidence: dict = {}
    note = ""
    if skip_probe:
        probe_evidence = {"skipped": True}
        note = "تخطي المسبار بطلب صريح (--skip-probe) — بيئة بلا شبكة."
    else:
        probe = diag.test_internet_connectivity()
        probe_evidence = probe
        shape_ok = isinstance(probe.get("reachable"), bool) \
            and "probe" in probe and "latency_ms" in probe
        if not shape_ok:
            return {"status": "failed", "evidence": dict(evidence, probe=probe),
                    "note": "شكل استجابة المسبار غير متوقع."}
        if not probe.get("reachable"):
            note = "المضيف غير قابل للوصول من هذه الشبكة (" \
                + str(probe.get("error", "?")) + ") — السلوك موثق بزمن واستثناء."
    return {"status": "passed", "evidence": dict(evidence, probe=probe_evidence),
            "note": note}


@check("27", "رؤية الحاسوب: بوابات الكاميرا في الكود — التشغيل الحي يدوي")
def s27_camera_gates() -> dict:
    evidence: dict = {}
    try:
        caps = _capabilities()
        evidence["camera_recognition_enabled_now"] = bool(caps.enabled("camera_recognition"))
    except Exception as exc:
        return {"status": "blocked", "evidence": {},
                "note": "تعذر قراءة سجل القدرات: " + type(exc).__name__}
    if not MAIN_PY.exists():
        return {"status": "blocked", "evidence": evidence,
                "note": "main.py غير موجود بجوار المستودع."}
    src = MAIN_PY.read_text(encoding="utf-8")
    gates = {
        "command_arabic_registered": ("حلل بالكاميرا" in src) and ("افحص بالكاميرا" in src),
        "emergency_stop_gate": "إيقاف الطوارئ مفعّل؛ لم أفتح الكاميرا" in src,
        "skill_gate": "enabled(\u0027camera_recognition\u0027)" in src,
        "privacy_gate": "وضع الخصوصية الخاص يمنع رفع صورة الكاميرا" in src,
    }
    evidence["gates"] = gates
    evidence["manual_live_steps"] = [
        "1) شغّل التطبيق على Windows وفعّل مهارة الكاميرا والتعرف البصري من مركز المهارات.",
        "2) اخرج من وضع الخصوصية الخاص (أو ابقَ فيه وتحقق أن الأمر يُرفض برسالة الخصوصية).",
        "3) أرسل: حلل بالكاميرا — وثّق الإطار المُحلل محليًا/السحابي حسب الوضع.",
        "4) كرر مع إيقاف الطوارئ مفعّلًا وتأكد أن الطلب يُرفض فورًا.",
    ]
    ok = all(gates.values())
    return {"status": "passed" if ok else "failed", "evidence": evidence,
            "note": "" if ok else "بوابة ناقصة في كود main.py."}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="قبول جهاز الأنظمة 12/13/27")
    parser.add_argument("--systems", default="12,13,27", help="أرقام الأنظمة مفصولة بفواصل")
    parser.add_argument("--output", default="artifacts/device-acceptance")
    parser.add_argument("--skip-probe", action="store_true",
                        help="تخطي مسبار الشبكة (بيئة بلا إنترنت)")
    args = parser.parse_args(argv)

    report: dict = {"script": "device_acceptance_12_13_27",
                    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "systems": {}, "notes": [], "summary": {}, "status": "passed"}
    failed = 0
    for system in [s.strip() for s in args.systems.split(",") if s.strip()]:
        entry = _CHECKS.get(system)
        if entry is None:
            report["systems"][system] = {"name": "?", "status": "unknown",
                                         "evidence": {}, "note": "لا فحص بهذا الرقم"}
            failed += 1
            continue
        name, fn = entry
        try:
            if system == "13" and args.skip_probe:
                result = fn(skip_probe=True)
            else:
                result = fn()
        except Exception as exc:
            result = {"status": "failed", "evidence": {},
                      "note": "استثناء غير متوقع: " + type(exc).__name__}
        report["systems"][system] = dict(result, name=name)
        status = result.get("status", "failed")
        print("[" + status.upper() + "] #" + system + " " + name)
        if status == "failed":
            failed += 1
        if result.get("note"):
            report["notes"].append("#" + system + ": " + result["note"])
    report["summary"] = {"checks": len(report["systems"]), "failed": failed}
    report["status"] = "passed" if failed == 0 else "failed"

    out_dir = (ROOT / args.output) if not Path(args.output).is_absolute() else Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "device-acceptance-12-13-27.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    print("التقرير: " + str(target))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
