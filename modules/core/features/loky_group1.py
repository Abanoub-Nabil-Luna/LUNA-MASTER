"""Operational services for LOKY feature group 1 (8 foundational features).

All extension and skill entries are metadata/allow-list based. No arbitrary
Python entrypoints are imported or executed by this module.
"""
from __future__ import annotations
import json, os, re, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from modules.core.providers.provider_registry import (
    PROVIDER_LABELS,
    normalize_provider,
)

try:
    import psutil
except Exception:
    psutil = None


class GroupOneServices:
    GROUP_NAME = "الأساسيات"
    FEATURES = [
        "مدير الموديلات والمزودين", "تنفيذ المهام المركبة", "تسجيل المهارات وإعادة تشغيلها",
        "مركز مراقبة الكمبيوتر", "التراجع واستعادة الملفات", "فريق المساعدين المتخصصين",
        "خريطة المعرفة المترابطة", "مصنع المهارات والإضافات"
    ]
    SAFE_SKILL_ACTIONS = {"memory.search", "knowledge.search", "system.status", "runtime.snapshot"}

    def __init__(self, project_dir: str | Path, foundation: Any, backup_manager: Any, profile_manager: Any):
        self.root = Path(project_dir).resolve()
        self.data_dir = self.root / "lok_data" / "group1"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.foundation, self.backups, self.profiles = foundation, backup_manager, profile_manager
        self.models_path = self.data_dir / "models.json"
        self.skills_path = self.data_dir / "skills.json"
        self.factory_path = self.data_dir / "skill_factory.json"
        self.handlers: dict[str, Callable[[dict[str, Any]], Any]] = {
            "memory.search": lambda p: self.foundation.memory.search(str(p.get("query", "")), limit=int(p.get("limit", 5))),
            "knowledge.search": lambda p: self.foundation.knowledge_base.search(str(p.get("query", ""))) if self.foundation.knowledge_base else [],
            "system.status": lambda p: self.foundation.status_report(),
            "runtime.snapshot": lambda p: self.foundation.runtime.snapshot(),
        }

    @staticmethod
    def _read(path: Path, default: Any) -> Any:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            return value if isinstance(value, type(default)) else default
        except (OSError, ValueError, TypeError):
            return default

    @staticmethod
    def _write(path: Path, value: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    # 1. Model/provider manager: stores endpoint/model metadata, never secrets.
    def list_models(self) -> list[dict[str, Any]]:
        return self._read(self.models_path, [])

    def add_model(self, provider: str, model: str, endpoint: str = "", api_key_env: str = "") -> dict[str, Any]:
        provider, model = provider.strip(), model.strip()
        if not provider or not model:
            raise ValueError("اسم المزود واسم الموديل مطلوبان.")
        if endpoint and not endpoint.startswith(("https://", "http://")):
            raise ValueError("عنوان المزود يجب أن يبدأ بـ https:// أو http://")
        if api_key_env and not re.fullmatch(r"[A-Z][A-Z0-9_]{1,80}", api_key_env):
            raise ValueError("اكتب اسم متغير البيئة فقط، وليس قيمة المفتاح.")
        rows = self.list_models()
        if any(x.get("provider", "").casefold() == provider.casefold() and x.get("model", "").casefold() == model.casefold() for x in rows):
            raise ValueError("الموديل مسجل بالفعل.")
        row = {"id": uuid.uuid4().hex, "provider": provider[:100], "model": model[:150],
               "endpoint": endpoint[:500], "api_key_env": api_key_env, "enabled": True,
               "created_at": datetime.now(timezone.utc).isoformat()}
        rows.append(row); self._write(self.models_path, rows)
        return row

    def activate_model(self, model_id: str) -> dict[str, Any]:
        rows = self.list_models()
        selected = next((x for x in rows if x.get("id") == model_id), None)
        if not selected:
            raise ValueError("الموديل غير موجود.")
        try:
            provider = normalize_provider(str(selected.get("provider", "")).strip())
        except ValueError as error:
            available = "، ".join(PROVIDER_LABELS.values())
            raise ValueError(f"المزود غير مدعوم. المتاح: {available}.") from error
        for row in rows:
            row["active"] = row.get("id") == model_id
            if row.get("id") == model_id:
                row["provider"] = provider
        self._write(self.models_path, rows)
        return selected

    def clear_active_model(self) -> bool:
        """Clear the active custom model when the user selects a registry default."""
        rows = self.list_models()
        changed = any(bool(row.get("active")) for row in rows)
        if changed:
            for row in rows:
                row["active"] = False
            self._write(self.models_path, rows)
        return changed

    def remove_model(self, model_id: str) -> bool:
        rows = self.list_models(); updated = [x for x in rows if x.get("id") != model_id]
        if len(updated) == len(rows): return False
        self._write(self.models_path, updated); return True

    # 2. Compound tasks: explicit DAG; execution only through registered safe actions.
    def create_compound_task(self, title: str, action: str | None = None, params: dict[str, Any] | None = None,
                             steps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        planned = steps or [{"id": "step1", "title": title, "action": action, "params": params or {}, "risk": "low"}]
        for step in planned:
            key = step.get("action")
            if key not in self.handlers:
                raise ValueError(f"الإجراء غير مسموح أو غير مسجل: {key}")
            self.foundation.orchestrator.register_handler(key, self.handlers[key])
            step.setdefault("risk", "low")
        return self.foundation.orchestrator.create_task(title, planned, project_id="group1")

    def run_task_step(self, task_id: str, step_id: str = "step1") -> dict[str, Any]:
        return self.foundation.orchestrator.execute_step(task_id, step_id)

    # 3. Skill registry/replay: skills can invoke allow-listed built-ins only.
    def list_skills(self) -> list[dict[str, Any]]:
        return self._read(self.skills_path, [])

    def register_skill(self, name: str, description: str, action: str) -> dict[str, Any]:
        name = name.strip()
        if not name or action not in self.SAFE_SKILL_ACTIONS:
            raise ValueError("اسم المهارة مطلوب، والإجراء يجب أن يكون من القائمة الآمنة.")
        rows = self.list_skills()
        if any(x.get("name", "").casefold() == name.casefold() for x in rows):
            raise ValueError("المهارة مسجلة بالفعل.")
        row = {"id": uuid.uuid4().hex, "name": name[:100], "description": description[:500],
               "action": action, "enabled": True, "runs": 0,
               "created_at": datetime.now(timezone.utc).isoformat()}
        rows.append(row); self._write(self.skills_path, rows); return row

    def run_skill(self, skill_id: str, params: dict[str, Any] | None = None) -> Any:
        rows = self.list_skills(); skill = next((x for x in rows if x.get("id") == skill_id), None)
        if not skill or not skill.get("enabled"): raise ValueError("المهارة غير موجودة أو متوقفة.")
        action = skill.get("action")
        if action not in self.handlers: raise ValueError("معالج المهارة غير مسموح.")
        result = self.handlers[action](params or {})
        skill["runs"] = int(skill.get("runs", 0)) + 1
        skill["last_run_at"] = datetime.now(timezone.utc).isoformat()
        self._write(self.skills_path, rows)
        return result

    # 4. Computer center: read-only device/process telemetry.
    def computer_snapshot(self) -> dict[str, Any]:
        if psutil is None:
            return {"available": False, "message": "ثبّت psutil لتفعيل مراقبة موارد الجهاز.", "processes": []}
        vm = psutil.virtual_memory()
        try: disk = psutil.disk_usage(str(self.root.anchor or "/"))
        except Exception: disk = None
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try: processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied): pass
        processes.sort(key=lambda x: float(x.get("memory_percent") or 0), reverse=True)
        return {"available": True, "cpu_percent": psutil.cpu_percent(interval=0.15),
                "ram_percent": vm.percent, "ram_total": vm.total, "ram_available": vm.available,
                "disk_percent": disk.percent if disk else None, "process_count": len(processes),
                "processes": processes[:12]}

    # 5. Backup/restore with explicit confirmation on restore.
    def create_backup(self) -> str:
        return str(self.backups.create_backup("group1"))

    def list_backups(self) -> list[str]:
        folder = self.root / "backups"
        return sorted((str(p) for p in folder.glob("*.zip")), reverse=True) if folder.exists() else []

    def restore_backup(self, archive: str, confirmed: bool = False) -> str:
        return self.backups.restore_backup(archive, confirm=confirmed)

    # 6. Specialist team: selectable operational personas already wired into prompt.
    def list_specialists(self) -> list[dict[str, str]]:
        from lok_assistant_profiles import PROFILES
        return [{"id": key, "name": value["label"], "description": value["prompt"],
                 "active": key == self.profiles.current} for key, value in PROFILES.items()]

    def select_specialist(self, specialist_id: str) -> str:
        return self.profiles.select(specialist_id)

    # 7. Knowledge graph: graph is derived from existing local memory, no fabricated links.
    def knowledge_graph(self) -> dict[str, Any]:
        data = self.foundation.memory.store.read()
        items = data.get("items", []) if isinstance(data, dict) else []
        nodes, edges = [], []
        for item in items[-300:]:
            nodes.append({"id": item.get("id"), "label": str(item.get("text", ""))[:90],
                          "project_id": item.get("project_id", "personal"), "tags": item.get("tags", [])})
        for i, left in enumerate(nodes):
            for right in nodes[i+1:]:
                shared = set(left["tags"]) & set(right["tags"])
                same_project = left["project_id"] == right["project_id"]
                if shared or same_project:
                    edges.append({"source": left["id"], "target": right["id"],
                                  "reason": ("وسوم مشتركة: " + ", ".join(sorted(shared))) if shared else "المشروع نفسه"})
                    if len(edges) >= 1000: break
            if len(edges) >= 1000: break
        return {"nodes": nodes, "edges": edges, "node_count": len(nodes), "edge_count": len(edges)}

    # 8. Skill factory: creates a safe metadata package, not executable code.
    def create_skill_package(self, name: str, description: str, action: str) -> dict[str, Any]:
        row = self.register_skill(name, description, action)
        packages = self._read(self.factory_path, [])
        package = {"package_id": uuid.uuid4().hex, "skill_id": row["id"], "name": row["name"],
                   "action": action, "manifest_version": 1,
                   "created_at": datetime.now(timezone.utc).isoformat(),
                   "execution_policy": "allowlisted-handler-only"}
        packages.append(package); self._write(self.factory_path, packages)
        return package

# Per-feature switches are shared with the Skills Center configuration.
def _guard_group_one(method_name: str, feature_key: str):
    original = getattr(GroupOneServices, method_name)
    def guarded(self, *args, **kwargs):
        self._require_feature(feature_key)
        return original(self, *args, **kwargs)
    guarded.__name__ = original.__name__
    guarded.__doc__ = original.__doc__
    setattr(GroupOneServices, method_name, guarded)


def _group_one_require_feature(self, key: str):
    path = self.root / 'group_features.json'
    try: data = json.loads(path.read_text(encoding='utf-8'))
    except Exception: data = {}
    if not data.get('groups', {}).get('group1', True) or not data.get('features', {}).get(key, True):
        raise RuntimeError('هذه الميزة أو المجموعة الأولى متوقفة. فعّلها من مركز المهارات أولًا.')

GroupOneServices._require_feature = _group_one_require_feature
for _method, _key in {
    'list_models':'g1_model_provider_manager','add_model':'g1_model_provider_manager','activate_model':'g1_model_provider_manager','remove_model':'g1_model_provider_manager',
    'create_compound_task':'g1_compound_tasks','run_task_step':'g1_compound_tasks',
    'list_skills':'g1_skill_registry','register_skill':'g1_skill_registry','run_skill':'g1_skill_registry',
    'computer_snapshot':'g1_computer_monitor',
    'create_backup':'g1_backup_restore','list_backups':'g1_backup_restore','restore_backup':'g1_backup_restore',
    'list_specialists':'g1_specialist_team','select_specialist':'g1_specialist_team',
    'knowledge_graph':'g1_knowledge_graph',
    'create_skill_package':'g1_skill_factory',
}.items():
    _guard_group_one(_method, _key)
