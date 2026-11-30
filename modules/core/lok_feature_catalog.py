"""Read-only, searchable view of the approved 160-feature LOKY catalogue.

The catalogue is intentionally separate from runtime capability switches: an
approved specification is not evidence that a feature is implemented.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any


class FeatureCatalog:
    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.path = self.project_dir / "data" / "catalogs" / "LOKY_ARCHITECTURE_MANIFEST_AR.json"
        legacy_path = self.project_dir / "LOKY_ARCHITECTURE_MANIFEST_AR.json"
        if not self.path.is_file() and legacy_path.is_file():
            self.path = legacy_path
        self.data: dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError) as exc:
            raise RuntimeError(f"تعذر قراءة كتالوج الميزات: {exc}") from exc
        features = data.get("features")
        groups = data.get("groups")
        if not isinstance(features, list) or len(features) != 160:
            raise ValueError("الكتالوج يجب أن يحتوي على 160 ميزة بالضبط.")
        numbers = [row.get("number") for row in features if isinstance(row, dict)]
        if len(numbers) != 160 or sorted(numbers) != list(range(1, 161)):
            raise ValueError("ترقيم الكتالوج غير مكتمل أو يحتوي على تكرار.")
        if not isinstance(groups, list) or len(groups) != 15:
            raise ValueError("يجب أن يحتوي الكتالوج على 15 مجموعة.")
        self.data = data

    def groups(self) -> list[str]:
        return [str(row.get("name", "")) for row in self.data.get("groups", [])]

    def rows(self, query: str = "", group: str = "الكل") -> list[dict[str, Any]]:
        needle = str(query or "").strip().casefold()
        result = []
        for row in self.data["features"]:
            if group != "الكل" and row.get("group") != group:
                continue
            searchable = " ".join((str(row.get("number", "")), str(row.get("id", "")),
                                   str(row.get("name", "")), str(row.get("group", "")),
                                   " ".join(row.get("core_systems", [])))).casefold()
            if needle and needle not in searchable:
                continue
            result.append(dict(row))
        return result

    def summary(self) -> dict[str, int]:
        return {"approved": len(self.data["features"]),
                "groups": len(self.data["groups"]),
                "audited": sum(1 for row in self.data["features"]
                               if row.get("implementation_state") != "requires_feature_level_audit"),
                "pending_audit": sum(1 for row in self.data["features"]
                                     if row.get("implementation_state") == "requires_feature_level_audit")}
