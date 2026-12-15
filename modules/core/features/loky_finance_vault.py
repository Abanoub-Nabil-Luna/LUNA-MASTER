# -*- coding: utf-8 -*-
"""إدارة المالية الشخصية (النظام 20): خزنة محلية معزولة الخصوصية.

قرار بناء موثق (2026-12-15): بيانات مالية حساسة جدًا — العزل من اليوم الأول:
1) لا شبكة إطلاقًا: لا استيراد لأي وحدة شبكة أو سحابة.
2) لا قراءة ولا كتابة قبل موافقة صريحة صرح بها المالك في الجلسة (grant_consent).
3) ملف بيانات منفصل في مجلد خاص (finance_private) لا تشاركه أنظمة أخرى.
4) التقارير صادقة: شهر بلا حركات يُقال إنه بلا حركات.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Callable

FEATURE_ID = "LOKY-020"


class FinancePrivacyError(PermissionError):
    """رفض عملية قبل موافقة الخصوصية الصريحة."""


class FinanceError(ValueError):
    """خطأ إدخال في حركة مالية أو ميزانية."""


def _safe_text(value: str, limit: int = 120) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise FinanceError("النص مطلوب ولا يمكن أن يكون فارغًا")
    return text[:limit]


class FinanceVault:
    """دفتر حركات وميزانيات محلي معزول — بلا شبكة وبلا مشاركة."""

    def __init__(
        self,
        project_dir: str | Path,
        *,
        clock: Callable[[], date] | None = None,
    ):
        self._dir = Path(project_dir) / "finance_private"
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "finance_vault.json"
        self._clock = clock or date.today
        self._consent = False
        self._transactions: list[dict[str, Any]] = []
        self._budgets: dict[str, float] = {}
        self._load()

    # ——— بوابة الخصوصية الصريحة
    def grant_consent(self) -> None:
        """موافقة صريحة من المالك: تُفعَّل في الجلسة ولا تُخزَّن أبدًا."""
        self._consent = True

    def revoke_consent(self) -> None:
        self._consent = False

    def _require_consent(self) -> None:
        if not self._consent:
            raise FinancePrivacyError(
                "بيانات مالية حساسة: مطلوبة موافقة صريحة أولًا عبر grant_consent()"
            )

    # ——— تحميل وحفظ (بعد الموافقة فقط)
    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(loaded, dict):
            self._transactions = [t for t in loaded.get("transactions", []) if isinstance(t, dict)]
            budgets = loaded.get("budgets", {})
            if isinstance(budgets, dict):
                self._budgets = {k: float(v) for k, v in budgets.items() if isinstance(v, (int, float))}

    def _save(self) -> None:
        self._require_consent()
        payload = {"transactions": self._transactions, "budgets": self._budgets}
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

    # ——— حركات
    def add_transaction(
        self,
        amount: float,
        *,
        kind: str,
        category: str,
        note: str = "",
    ) -> dict[str, Any]:
        self._require_consent()
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
            raise FinanceError("المبلغ يجب أن يكون رقمًا موجبًا")
        if kind not in ("income", "expense"):
            raise FinanceError("نوع الحركة يجب أن يكون income أو expense")
        entry = {
            "id": "T-" + uuid.uuid4().hex[:6],
            "amount": round(float(amount), 2),
            "kind": kind,
            "category": _safe_text(category, 60),
            "note": _safe_text(note, 200) if note else "",
            "day": self._clock().isoformat(),
        }
        self._transactions.append(entry)
        self._save()
        return dict(entry)

    def list_transactions(self, *, month: str | None = None) -> list[dict[str, Any]]:
        """الشهر بصيغة YYYY-MM؛ بلا شهر = كل الحركات."""
        self._require_consent()
        if month is None:
            return [dict(t) for t in self._transactions]
        return [dict(t) for t in self._transactions if t["day"][:7] == month]

    # ——— ميزانيات
    def set_budget(self, category: str, monthly_limit: float) -> dict[str, Any]:
        self._require_consent()
        clean = _safe_text(category, 60)
        if not isinstance(monthly_limit, (int, float)) or isinstance(monthly_limit, bool) or monthly_limit <= 0:
            raise FinanceError("حد الميزانية يجب أن يكون رقمًا موجبًا")
        self._budgets[clean] = round(float(monthly_limit), 2)
        self._save()
        return {"category": clean, "monthly_limit": self._budgets[clean]}

    # ——— تقرير شهري صادق
    def monthly_report(self, month: str) -> dict[str, Any]:
        self._require_consent()
        if len(month) != 7 or month[4] != "-" or not month[:4].isdigit() or not month[5:].isdigit():
            raise FinanceError("صيغة الشهر يجب أن تكون YYYY-MM")
        rows = self.list_transactions(month=month)
        income = round(sum(t["amount"] for t in rows if t["kind"] == "income"), 2)
        expense = round(sum(t["amount"] for t in rows if t["kind"] == "expense"), 2)
        by_category: dict[str, float] = {}
        for t in rows:
            if t["kind"] == "expense":
                by_category[t["category"]] = round(by_category.get(t["category"], 0.0) + t["amount"], 2)
        budgets_status = []
        for category, limit in sorted(self._budgets.items()):
            spent = by_category.get(category, 0.0)
            budgets_status.append({
                "category": category,
                "limit": limit,
                "spent": spent,
                "over": spent > limit,
            })
        return {
            "month": month,
            "transactions": len(rows),
            "income": income,
            "expense": expense,
            "net": round(income - expense, 2),
            "by_category": dict(sorted(by_category.items())),
            "budgets": budgets_status,
        }

    def report_text(self, month: str) -> str:
        report = self.monthly_report(month)
        lines = [f"الخزنة المالية — تقرير {month} (محلي معزول)"]
        if report["transactions"] == 0:
            lines.append("لا حركات مالية هذا الشهر.")
            return "\n".join(lines)
        lines.append(f"دخل: {report['income']} — مصروف: {report['expense']} — صافي: {report['net']}")
        for category, total in report["by_category"].items():
            lines.append(f"- مصروف {category}: {total}")
        for item in report["budgets"]:
            state = "تجاوز الميزانية!" if item["over"] else "ضمن الميزانية"
            lines.append(f"- ميزانية {item['category']}: {item['spent']}/{item['limit']} — {state}")
        return "\n".join(lines)
