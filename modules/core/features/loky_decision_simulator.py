# -*- coding: utf-8 -*-
"""مُحاكي القرار (النظام 39): مقارنة سيناريوهات فوق الإدراك (2).

قرار بناء موثق (2026-12-15): تنفيذ صغير قابل للاختبار فوق طبقة الإدراك —
تقييم المخاطر يُستعار من loky_cognition.predict_risks، والأرقام كلها
من المالك نفسه (أوزان معايير ودرجات سيناريوهات): المحاكي لا يخترع رقمًا
ولا يحسم نيابة عن المستخدم — يرتّب ويصرّح بمنهج الحساب.
"""
from __future__ import annotations

import json
import math
import os
import threading
import uuid
from datetime import date
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component, path_lock
from typing import Any, Callable

FEATURE_ID = "LOKY-039"
_MAX_DECISIONS = 500
_MAX_SCENARIOS_PER_DECISION = 100
_MAX_STORE_BYTES = 2 * 1024 * 1024


class SimulatorError(ValueError):
    """خطأ إدخال في قرار أو سيناريو."""


def _safe_text(value: str, limit: int = 160) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise SimulatorError("النص مطلوب ولا يمكن أن يكون فارغًا")
    if len(text) > limit:
        raise SimulatorError(f"النص لا يتجاوز {limit} حرفًا")
    return text


def _default_risk_fn(text: str) -> list[str] | None:
    """مخاطر من الإدراك (2)؛ None تعني أن الفحص غير متاح، لا أن المخاطر صفر."""
    try:
        from loky_cognition import predict_risks  # noqa: PLC0415
        result = predict_risks(text)
    except Exception:
        return None
    if not isinstance(result, (list, tuple)):
        return None
    return [str(item)[:240] for item in result if isinstance(item, str) and item.strip()][:20]


class ScenarioLab:
    """قرارات بمعايير موزونة وسيناريوهات مقارنة — تخزين محلي ذري."""

    def __init__(self, project_dir: str | Path, *, risk_fn: Callable[[str], list[str]] | None = None):
        self._dir = Path(project_dir)
        self._path = self._dir / "decision_simulator.json"
        if has_reparse_component(self._path):
            raise SimulatorError("مسار محاكي القرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._risk_fn = risk_fn or _default_risk_fn
        self._decisions: list[dict[str, Any]] = []
        self._lock = path_lock(self._path)
        self._load()

    def _load(self) -> None:
        if has_reparse_component(self._path):
            raise SimulatorError("مسار محاكي القرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        if not self._path.exists():
            return
        if self._path.stat().st_size > _MAX_STORE_BYTES:
            raise SimulatorError("ملف محاكي القرار تجاوز الحد الآمن.")
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise SimulatorError("ملف محاكي القرار تالف؛ لم يتم استبداله تلقائيًا.") from exc
        if not isinstance(loaded, dict) or not isinstance(loaded.get("decisions"), list):
            raise SimulatorError("بنية ملف محاكي القرار غير صالحة.")
        if len(loaded["decisions"]) > _MAX_DECISIONS:
            raise SimulatorError("عدد القرارات تجاوز الحد الآمن.")
        decisions = []
        decision_ids = set()
        for decision in loaded["decisions"]:
            if not isinstance(decision, dict):
                raise SimulatorError("يحتوي سجل القرارات على عنصر غير صالح.")
            try:
                item_id = str(decision["id"])
                title = _safe_text(decision["title"])
                criteria = decision["criteria"]
                scenarios = decision["scenarios"]
                if not item_id or item_id in decision_ids or not isinstance(criteria, dict) or not criteria:
                    raise ValueError("invalid decision fields")
                if not isinstance(scenarios, list) or len(scenarios) > _MAX_SCENARIOS_PER_DECISION:
                    raise ValueError("invalid scenarios")
                weights = {}
                for name, weight in criteria.items():
                    clean_name = _safe_text(name, 60)
                    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
                        raise ValueError("invalid criterion weight type")
                    value = float(weight)
                    if not math.isfinite(value) or value <= 0 or clean_name in weights:
                        raise ValueError("invalid criterion weight")
                    weights[clean_name] = value
                total = sum(weights.values())
                if not math.isfinite(total) or total <= 0:
                    raise ValueError("invalid criterion total")
                normalized = {key: value / total for key, value in weights.items()}
                valid_scenarios = []
                scenario_ids = set()
                for scenario in scenarios:
                    if not isinstance(scenario, dict):
                        raise ValueError("invalid scenario")
                    scenario_id = str(scenario["id"])
                    scenario_name = _safe_text(scenario["name"])
                    scores = scenario["scores"]
                    if scenario_id in scenario_ids or not isinstance(scores, dict):
                        raise ValueError("invalid scenario id/scores")
                    clean_scores = {}
                    for key, score in scores.items():
                        if key not in normalized:
                            raise ValueError("unknown criterion")
                        number = float(score)
                        if not math.isfinite(number) or not 0 <= number <= 10:
                            raise ValueError("invalid score")
                        clean_scores[key] = number
                    if set(clean_scores) != set(normalized):
                        raise ValueError("missing criterion score")
                    scenario_ids.add(scenario_id)
                    notes = str(scenario.get("notes", "") or "")
                    if len(notes) > 300:
                        raise ValueError("notes too long")
                    valid_scenarios.append({
                        "id": scenario_id, "name": scenario_name,
                        "scores": clean_scores, "notes": notes,
                    })
                created = str(decision.get("created_on") or date.today().isoformat())
                date.fromisoformat(created)
                decisions.append({
                    "id": item_id, "title": title, "criteria": normalized,
                    "scenarios": valid_scenarios, "created_on": created,
                })
                decision_ids.add(item_id)
            except Exception as exc:
                raise SimulatorError("يحتوي ملف محاكي القرار على سجل غير صالح.") from exc
        self._decisions = decisions

    def _save(self) -> None:
        if len(self._decisions) > _MAX_DECISIONS:
            raise SimulatorError("تم بلوغ الحد الأقصى للقرارات.")
        payload = {"decisions": self._decisions}
        if has_reparse_component(self._path):
            raise SimulatorError("مسار محاكي القرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise SimulatorError("مسار محاكي القرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        encoded = json.dumps(payload, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > _MAX_STORE_BYTES:
            raise SimulatorError("ملف محاكي القرار تجاوز حد الحجم.")
        tmp = self._dir / f".decision-simulator-{uuid.uuid4().hex}.tmp"
        try:
            with tmp.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(self._path):
                raise SimulatorError("مسار محاكي القرار يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
            os.replace(tmp, self._path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    # ——— قرارات
    def create_decision(self, title: str, criteria: dict[str, float]) -> dict[str, Any]:
        clean = _safe_text(title)
        if not isinstance(criteria, dict) or not criteria:
            raise SimulatorError("معايير القرار مطلوبة (قاموس غير فارغ)")
        weights: dict[str, float] = {}
        for name, weight in criteria.items():
            key = _safe_text(str(name), 60)
            if key in weights:
                raise SimulatorError(f"اسم معيار مكرر بعد التنظيف: {key}")
            if (
                not isinstance(weight, (int, float)) or isinstance(weight, bool)
                or not math.isfinite(float(weight)) or not 0 < float(weight) <= 1_000_000_000
            ):
                raise SimulatorError(f"وزن المعيار {key} يجب أن يكون رقمًا موجبًا محدودًا")
            weights[key] = float(weight)
        total = sum(weights.values())
        if not math.isfinite(total) or total <= 0:
            raise SimulatorError("مجموع أوزان المعايير غير صالح")
        names = list(weights)
        normalized = {key: weights[key] / total for key in names[:-1]}
        normalized[names[-1]] = max(0.0, 1.0 - sum(normalized.values()))
        decision = {
            "id": "D-" + uuid.uuid4().hex[:12],
            "title": clean,
            "criteria": normalized,
            "scenarios": [],
            "created_on": date.today().isoformat(),
        }
        with self._lock:
            self._load()
            if len(self._decisions) >= _MAX_DECISIONS:
                raise SimulatorError("تم بلوغ الحد الأقصى للقرارات.")
            self._decisions.append(decision)
            try:
                self._save()
            except Exception:
                self._decisions.pop()
                raise
        return dict(decision)

    def add_scenario(
        self,
        decision_id: str,
        name: str,
        *,
        scores: dict[str, float],
        notes: str = "",
    ) -> dict[str, Any]:
        clean = _safe_text(name)
        if not isinstance(scores, dict):
            raise SimulatorError("درجات السيناريو يجب أن تكون قاموس معيار → درجة")
        clean_notes = _safe_text(notes, 300) if notes else ""
        with self._lock:
            self._load()
            decision = self._find(decision_id)
            graded: dict[str, float] = {}
            for criterion, score in scores.items():
                if criterion not in decision["criteria"]:
                    raise SimulatorError(f"معيار غير معروف في هذا القرار: {criterion}")
                if (
                    not isinstance(score, (int, float)) or isinstance(score, bool)
                    or not math.isfinite(float(score)) or not 0 <= score <= 10
                ):
                    raise SimulatorError(f"درجة المعيار {criterion} يجب أن تكون بين 0 و 10")
                graded[criterion] = float(score)
            missing = set(decision["criteria"]) - set(graded)
            if missing:
                raise SimulatorError("معايير ناقصة في السيناريو: " + "، ".join(sorted(missing)))
            scenario = {
                "id": "S-" + uuid.uuid4().hex[:12],
                "name": clean,
                "scores": graded,
                "notes": clean_notes,
            }
            if len(decision["scenarios"]) >= _MAX_SCENARIOS_PER_DECISION:
                raise SimulatorError("تم بلوغ الحد الأقصى لسيناريوهات القرار.")
            decision["scenarios"].append(scenario)
            try:
                self._save()
            except Exception:
                decision["scenarios"].pop()
                raise
            return dict(scenario)

    # ——— تقييم صادق
    def evaluate(self, decision_id: str) -> dict[str, Any]:
        with self._lock:
            self._load()
            decision = self._find(decision_id)
            if not decision["scenarios"]:
                raise SimulatorError("لا سيناريوهات بعد — أضف سيناريو أولًا")
            snapshot = {
                "id": decision["id"],
                "title": decision["title"],
                "criteria": dict(decision["criteria"]),
                "scenarios": [
                    {
                        "id": scenario["id"],
                        "name": scenario["name"],
                        "scores": dict(scenario["scores"]),
                        "notes": scenario["notes"],
                    }
                    for scenario in decision["scenarios"]
                ],
            }

        ranked = []
        for scenario in snapshot["scenarios"]:
            weighted = sum(
                scenario["scores"][criterion] * weight
                for criterion, weight in snapshot["criteria"].items()
            )
            risk_result = self._risk_fn(scenario["name"] + " " + scenario["notes"])
            risk_available = isinstance(risk_result, (list, tuple))
            risks = [
                str(item)[:240] for item in risk_result
                if isinstance(item, str) and item.strip()
            ][:20] if risk_available else []
            ranked.append({
                "id": scenario["id"],
                "name": scenario["name"],
                "weighted_score": round(weighted, 4),
                "risks": risks,
                "risk_assessment_available": risk_available,
                "notes": scenario["notes"],
            })
        ranked.sort(key=lambda item: (-item["weighted_score"], item["name"]))
        return {
            "decision_id": snapshot["id"],
            "title": snapshot["title"],
            "criteria": snapshot["criteria"],
            "ranking": ranked,
            "leader": ranked[0]["name"],
            "method_ar": "متوسط موزون بدرجات المالك (0-10) لكل معيار — لا أرقام مُختلقة ولا حسم نيابة عن المستخدم",
        }

    def report_text(self, decision_id: str) -> str:
        result = self.evaluate(decision_id)
        lines = [f"مُحاكي القرار — {result['title']}"]
        lines.append("المنهج: " + result["method_ar"])
        for i, item in enumerate(result["ranking"], start=1):
            if not item.get("risk_assessment_available", False):
                risks = " — لم تتوفر مراجعة المخاطر لهذا البديل"
            else:
                risks = f" — مخاطر: {'؛ '.join(item['risks'])}" if item["risks"] else " — لم يرصد فحص المخاطر المعلن عناصر"
            lines.append(f"{i}. {item['name']}: {item['weighted_score']}{risks}")
        lines.append(f"الأفضل حاليًا: {result['leader']} (القرار النهائي للمالك)")
        return "\n".join(lines)

    def list_decisions(self) -> list[dict[str, Any]]:
        with self._lock:
            self._load()
            return [
                {"id": d["id"], "title": d["title"], "scenarios": len(d["scenarios"])}
                for d in self._decisions
            ]

    def _find(self, decision_id: str) -> dict[str, Any]:
        with self._lock:
            self._load()
            for decision in self._decisions:
                if decision["id"] == decision_id:
                    return decision
            raise SimulatorError(f"لا يوجد قرار بالمعرّف {decision_id}")
