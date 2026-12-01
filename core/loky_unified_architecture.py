"""Unified index for LOKY's approved specifications and runtime capabilities.

The 226 inventory is composed of 160 approved architecture specifications plus
66 existing runtime capability switches. Both are indexed under the same 11
core systems; specification records are never misreported as implemented code.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


GROUP_TO_SYSTEMS: dict[str, tuple[str, ...]] = {
    "الشخصية والتفاعل": ("experience_layer", "cognitive_core"),
    "الذكاء والتحليل": ("cognitive_core", "agent_orchestrator", "knowledge_truth"),
    "الذكاء والذاكرة": ("unified_memory", "cognitive_core"),
    "التعلم والتطوير": ("cognitive_core", "unified_memory", "agent_orchestrator"),
    "الصوت والتواصل": ("multimodal_perception", "experience_layer"),
    "التحكم بالكمبيوتر": ("action_tool_layer", "security_governance", "runtime_resource"),
    "الملفات والمحتوى": ("action_tool_layer", "multimodal_perception", "security_governance"),
    "الاستقلالية والمبادرة": ("agent_orchestrator", "reliability_recovery"),
    "الأمان والتحكم": ("security_governance", "action_tool_layer"),
    "الحماية والأمان": ("security_governance", "reliability_recovery"),
    "البرمجة والتطوير": ("cognitive_core", "action_tool_layer", "reliability_recovery", "extensibility_platform"),
    "الإنترنت والمعرفة": ("knowledge_truth", "unified_memory", "security_governance"),
    "التخصيص والترفيه": ("experience_layer", "action_tool_layer"),
    "مستقبلية": ("multimodal_perception", "extensibility_platform"),
}


class UnifiedArchitectureRegistry:
    """Indexes all 226 source records under the same 11 architectural systems."""

    def __init__(self, project_dir: str | Path, capabilities: Any):
        self.project_dir = Path(project_dir).resolve()
        self.capabilities = capabilities
        self.manifest_path = self.project_dir / "data" / "catalogs" / "LOKY_ARCHITECTURE_MANIFEST_AR.json"
        legacy_path = self.project_dir / "LOKY_ARCHITECTURE_MANIFEST_AR.json"
        if not self.manifest_path.is_file() and legacy_path.is_file():
            self.manifest_path = legacy_path
        self.manifest: dict[str, Any] = {}
        self.records: list[dict[str, Any]] = []
        self.systems: list[dict[str, Any]] = []
        self.reload()

    def reload(self) -> None:
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        systems = data.get("core_systems")
        specs = data.get("features")
        if not isinstance(systems, list) or len(systems) != 11:
            raise ValueError("المعمارية الموحدة تتطلب 11 نظامًا أساسيًا.")
        if not isinstance(specs, list) or len(specs) != 160:
            raise ValueError("سجل المواصفات يجب أن يحتوي على 160 عنصرًا.")
        system_ids = {str(item.get("id")) for item in systems}
        if len(system_ids) != 11:
            raise ValueError("معرفات الأنظمة الأساسية مكررة أو غير مكتملة.")

        records: list[dict[str, Any]] = []
        seen = set()
        for spec in specs:
            if not isinstance(spec, dict):
                raise ValueError("سجل مواصفة غير صالح.")
            mapped = [x for x in spec.get("core_systems", []) if x in system_ids]
            if not mapped:
                raise ValueError(f"المواصفة {spec.get('id')} غير مرتبطة بأي نظام.")
            key = f"spec:{spec.get('id')}"
            if key in seen:
                raise ValueError("معرف مواصفة مكرر.")
            seen.add(key)
            records.append({
                "key": key, "source": "approved_specification",
                "id": spec.get("id"), "number": spec.get("number"),
                "name": spec.get("name", ""), "group": spec.get("group", ""),
                "systems": mapped,
                "state": spec.get("implementation_state", "requires_feature_level_audit"),
                "specification_state": spec.get("specification_state", "approved"),
                "runtime_switch": None,
            })

        capability_rows = self.capabilities.rows()
        if len(capability_rows) != 66:
            raise ValueError(f"سجل القدرات التشغيلية يجب أن يحتوي على 66 عنصرًا؛ الموجود {len(capability_rows)}.")
        for row in capability_rows:
            key = f"runtime:{row['key']}"
            if key in seen:
                raise ValueError("مفتاح قدرة تشغيلية مكرر.")
            seen.add(key)
            mapped = [x for x in GROUP_TO_SYSTEMS.get(row.get("group", ""), ()) if x in system_ids]
            if not mapped:
                raise ValueError(f"القدرة {row.get('key')} غير مرتبطة بنظام معماري.")
            records.append({
                "key": key, "source": "runtime_capability",
                "id": row["key"], "number": None,
                "name": row.get("label", row["key"]), "group": row.get("group", ""),
                "systems": list(mapped), "state": row.get("state", "unknown"),
                "specification_state": None, "runtime_switch": row["key"],
                "enabled": bool(row.get("enabled", False)),
            })

        if len(records) != 226:
            raise ValueError(f"الفهرس الموحد يجب أن يحتوي على 226 سجلًا؛ الموجود {len(records)}.")
        self.manifest = data
        self.systems = [dict(x) for x in systems]
        self.records = records

    def summary(self) -> dict[str, int]:
        return {
            "total": len(self.records),
            "systems": len(self.systems),
            "approved_specifications": sum(x["source"] == "approved_specification" for x in self.records),
            "runtime_capabilities": sum(x["source"] == "runtime_capability" for x in self.records),
            "runtime_enabled": sum(x.get("enabled", False) for x in self.records if x["source"] == "runtime_capability"),
            "pending_audit": sum(x["state"] == "requires_feature_level_audit" for x in self.records),
        }

    def by_system(self, system_id: str) -> list[dict[str, Any]]:
        if system_id not in {x["id"] for x in self.systems}:
            raise KeyError(system_id)
        return [dict(x) for x in self.records if system_id in x["systems"]]

    def system_guidance(self) -> str:
        summary = self.summary()
        names = "؛ ".join(x["name"] for x in self.systems)
        return (
            f"الفهرس المعماري الموحد يربط {summary['total']} سجلًا ضمن {summary['systems']} أنظمة مشتركة: {names}. "
            f"يتكون من {summary['approved_specifications']} مواصفة معتمدة و{summary['runtime_capabilities']} قدرة تشغيلية موجودة. "
            "المواصفة ليست دليل تنفيذ؛ لا تدّع اكتمال قدرة إلا إذا كانت حالتها التشغيلية تسمح بذلك. "
            "تُستخدم مفاتيح التشغيل الحالية للقدرات التشغيلية، وتظل موافقات الأمان مطلوبة للأفعال الحساسة."
        )
