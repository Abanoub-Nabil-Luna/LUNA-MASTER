"""مزامنة حالات الأنظمة الستين من ملف التدقيق (مصدر الحقيقة الوحيد).

يقرأ data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json ثم:
1. يتحقق من وجود كل ملف دليل مذكور (كود/اختبارات) — يفشل بصوت عالٍ عند غياب الدليل.
2. يحدّث حقول implementation_state/runtime_connected/verified في
   data/catalogs/LOKY_SYSTEMS_60_CATALOG_AR.json.
3. يحدّث نفس الحقول في سجل التشغيل modules/core/loky_system_registry.py
   (كل سجل SYSTEMS على سطر واحد).

قاعدة صارمة: لا يُرقّى أي نظام بدون أدلة موجودة فعلًا، ولا تُخفَّض الحالة
إلا بقرار موثق في ملف التدقيق نفسه.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
AUDIT = BASE / "data/catalogs/LOKY_SYSTEMS_60_AUDIT_AR.json"
CATALOG = BASE / "data/catalogs/LOKY_SYSTEMS_60_CATALOG_AR.json"
REGISTRY = BASE / "modules/core/core_foundation/loky_system_registry.py"

ALLOWED_STATES = {
    "verified_complete",
    "implemented_needs_device_test",
    "partial",
    "needs_setup",
    "specification_only",
    "blocked",
    "deprecated",
}


def main() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    systems = audit["systems"]
    assert len(systems) == 60, f"expected 60 audited systems, got {len(systems)}"
    assert len({s["id"] for s in systems}) == 60, "duplicate system ids in audit"

    missing: list[str] = []
    for s in systems:
        assert s["implementation_state"] in ALLOWED_STATES, s["id"]
        if s["implementation_state"] == "specification_only":
            continue
        if not s["evidence"]["code_files"]:
            raise SystemExit(f"{s['id']}: non-specification state requires code evidence")
        for rel in s["evidence"]["code_files"] + s["evidence"]["test_files"]:
            if not (BASE / rel).is_file():
                missing.append(f"{s['id']}: {rel}")
    if missing:
        raise SystemExit("أدلة غير موجودة:\n" + "\n".join(missing))

    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in catalog["systems"]}
    assert set(by_id) == {s["id"] for s in systems}, "catalog/audit id mismatch"
    changed = 0
    for s in systems:
        target = by_id[s["id"]]
        for field in ("implementation_state", "runtime_connected", "verified"):
            if target[field] != s[field]:
                target[field] = s[field]
                changed += 1
    CATALOG.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    registry_text = REGISTRY.read_text(encoding="utf-8")
    state_by_id = {s["id"]: s for s in systems}
    lines = registry_text.splitlines(keepends=True)
    out = []
    registry_changed = 0
    for line in lines:
        m = re.search(r"'id': '([a-z0-9_]+)'", line)
        if m and "'implementation_state':" in line and m.group(1) in state_by_id:
            s = state_by_id[m.group(1)]
            new_line = re.sub(
                r"'implementation_state': '[^']*'",
                f"'implementation_state': '{s['implementation_state']}'",
                line,
            )
            new_line = re.sub(
                r"'runtime_connected': (True|False)",
                f"'runtime_connected': {s['runtime_connected']}",
                new_line,
            )
            new_line = re.sub(
                r"'verified': (True|False)",
                f"'verified': {s['verified']}",
                new_line,
            )
            if new_line != line:
                registry_changed += 1
            out.append(new_line)
        else:
            out.append(line)
    REGISTRY.write_text("".join(out), encoding="utf-8")

    print(
        f"synced 60 systems from audit: catalog fields changed={changed}, "
        f"registry records updated={registry_changed}"
    )


if __name__ == "__main__":
    main()
