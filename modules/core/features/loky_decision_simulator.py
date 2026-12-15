# -*- coding: utf-8 -*-
"""مُحاكي القرار (النظام 39): مقارنة سيناريوهات فوق الإدراك (2).

قرار بناء موثق (2026-12-15): تنفيذ صغير قابل للاختبار فوق طبقة الإدراك —
تقييم المخاطر يُستعار من loky_cognition.predict_risks، والأرقام كلها
من المالك نفسه (أوزان معايير ودرجات سيناريوهات): المحاكي لا يخترع رقمًا
ولا يحسم نيابة عن المستخدم — يرتّب ويصرّح بمنهج الحساب.
"""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Callable

FEATURE_ID = "LOKY-039"


class SimulatorError(ValueError):
    """خطأ إدخال في قرار أو سيناريو."""


def _safe_text(value: str, limit: int = 160) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise SimulatorError("النص مطلوب ولا يمكن أن يكون فارغًا")
    return text[:limit]


def _default_risk_fn(text: str) -> list[str]:
    """تقييم المخاطر من طبقة الإدراك (2)؛ عند غيابه: لا مخاطر معلنة بصدق."""
    try:
        from loky_cognition import predict_risks  # noqa: PLC0415
    except Exception:
        return []
    try:
        return list(predict_risks(text))
    except Exception:
        return []


class ScenarioLab:
    """قرارات بمعايير موزونة وسيناريوهات مقارنة — تخزين محلي ذري."""

    def __init__(self, project_dir: str | Path, *, risk_fn: Callable[[str], list[str]] | None = None):
        self._dir = Path(project_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "decision_simulator.json"
        self._risk_fn = risk_fn or _default_risk_fn
        self._decisions: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(loaded, dict):
            self._decisions = [d for d in loaded.get("decisions", []) if isinstance(d, dict)]

    def _save(self) -> None:
        payload = {"decisions": self._decisions}
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

    # ——— قرارات
    def create_decision(self, title: str, criteria: dict[str, float]) -> dict[str, Any]:
        clean = _safe_text(title)
        if not isinstance(criteria, dict) or not criteria:
            raise SimulatorError("معايير القرار مطلوبة (قاموس غير فارغ)")
        weights: dict[str, float] = {}
        for name, weight in criteria.items():
            key = _safe_text(str(name), 60)
            if not isinstance(weight, (int, float)) or isinstance(weight, bool) or weight <= 0:
                raise SimulatorError(f"وزن المعيار {key} يجب أن يكون رقمًا موجبًا")
            weights[key] = float(weight)
        total = sum(weights.values())
        decision = {
            "id": "D-" + uuid.uuid4().hex[:6],
            "title": clean,
            "criteria": {k: round(v / total, 6) for k, v in weights.items()},
            "scenarios": [],
            "created_on": "",
        }
        self._decisions.append(decision)
        self._save()
        return dict(decision)

    def add_scenario(
        self,
        decision_id: str,
        name: str,
        *,
        scores: dict[str, float],
        notes: str = "",
    ) -> dict[str, Any]:
        decision = self._find(decision_id)
        clean = _safe_text(name)
        if not isinstance(scores, dict):
            raise SimulatorError("درجات السيناريو يجب أن تكون قاموس معيار → درجة")
        graded: dict[str, float] = {}
        for criterion, score in scores.items():
            if criterion not in decision["criteria"]:
                raise SimulatorError(f"معيار غير معروف في هذا القرار: {criterion}")
            if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 10:
                raise SimulatorError(f"درجة المعيار {criterion} يجب أن تكون بين 0 و 10")
            graded[criterion] = float(score)
        missing = set(decision["criteria"]) - set(graded)
        if missing:
            raise SimulatorError("معايير ناقصة في السيناريو: " + "، ".join(sorted(missing)))
        scenario = {
            "id": "S-" + uuid.uuid4().hex[:6],
            "name": clean,
            "scores": graded,
            "notes": _safe_text(notes, 300) if notes else "",
        }
        decision["scenarios"].append(scenario)
        self._save()
        return dict(scenario)

    # ——— تقييم صادق
    def evaluate(self, decision_id: str) -> dict[str, Any]:
        decision = self._find(decision_id)
        if not decision["scenarios"]:
            raise SimulatorError("لا سيناريوهات بعد — أضف سيناريو أولًا")
        ranked = []
        for scenario in decision["scenarios"]:
            weighted = sum(
                scenario["scores"][c] * w for c, w in decision["criteria"].items()
            )
            risks = self._risk_fn(scenario["name"] + " " + scenario["notes"])
            ranked.append({
                "id": scenario["id"],
                "name": scenario["name"],
                "weighted_score": round(weighted, 4),
                "risks": risks,
                "notes": scenario["notes"],
            })
        ranked.sort(key=lambda item: (-item["weighted_score"], item["name"]))
        return {
            "decision_id": decision["id"],
            "title": decision["title"],
            "criteria": dict(decision["criteria"]),
            "ranking": ranked,
            "leader": ranked[0]["name"],
            "method_ar": "متوسط موزون بدرجات المالك (0-10) لكل معيار — لا أرقام مُختلقة ولا حسم نيابة عن المستخدم",
        }

    def report_text(self, decision_id: str) -> str:
        result = self.evaluate(decision_id)
        lines = [f"مُحاكي القرار — {result['title']}"]
        lines.append("المنهج: " + result["method_ar"])
        for i, item in enumerate(result["ranking"], start=1):
            risks = f" — مخاطر: {'؛ '.join(item['risks'])}" if item["risks"] else ""
            lines.append(f"{i}. {item['name']}: {item['weighted_score']}{risks}")
        lines.append(f"الأفضل حاليًا: {result['leader']} (القرار النهائي للمالك)")
        return "\n".join(lines)

    def list_decisions(self) -> list[dict[str, Any]]:
        return [
            {"id": d["id"], "title": d["title"], "scenarios": len(d["scenarios"])}
            for d in self._decisions
        ]

    def _find(self, decision_id: str) -> dict[str, Any]:
        for decision in self._decisions:
            if decision["id"] == decision_id:
                return decision
        raise SimulatorError(f"لا يوجد قرار بالمعرّف {decision_id}")
