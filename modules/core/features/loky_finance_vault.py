# -*- coding: utf-8 -*-
"""خزنة مالية شخصية محلية ومشفرة.

بيانات المال لا تُقرأ أو تُكتب قبل موافقة الجلسة. على Windows يستخدم DPAPI
للمستخدم الحالي، ولا يوجد تخزين نصي صريح كمسار رجوع. الاختبارات فقط يمكنها
حقن Protector تجريبي واضح.
"""
from __future__ import annotations

import json
import math
import os
import threading
import uuid
from datetime import date, datetime
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component, path_lock
from typing import Any, Callable

FEATURE_ID = "LOKY-020"
MAX_TRANSACTIONS = 10_000
MAX_STORE_BYTES = 4 * 1024 * 1024
MAX_AMOUNT = 1_000_000_000_000


class FinancePrivacyError(PermissionError):
    """رفض عملية قبل موافقة الخصوصية الصريحة أو عند غياب الحماية."""


class FinanceError(ValueError):
    """خطأ إدخال في حركة مالية أو ميزانية."""


def _safe_text(value: str, limit: int = 120) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise FinanceError("النص مطلوب ولا يمكن أن يكون فارغًا")
    if len(text) > limit:
        raise FinanceError(f"النص لا يتجاوز {limit} حرفًا")
    return text


def _positive_money(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FinanceError(f"{label} يجب أن يكون رقمًا موجبًا")
    number = float(value)
    if not math.isfinite(number) or not 0 < number <= MAX_AMOUNT:
        raise FinanceError(f"{label} يجب أن يكون رقمًا موجبًا محدودًا")
    return round(number, 2)


class FinanceVault:
    """دفتر حركات وميزانيات محلي مشفر، لا يشارك بياناته مع أي نظام آخر."""

    def __init__(
        self,
        project_dir: str | Path,
        *,
        clock: Callable[[], date] | None = None,
        protector: Any | None = None,
    ):
        self._root = Path(project_dir).expanduser()
        self._dir = self._root / "finance_private"
        self._path = self._dir / "finance_vault.dpapi"
        self._clock = clock or date.today
        self._protector = protector
        self._consent = False
        self._loaded = False
        self._transactions: list[dict[str, Any]] = []
        self._budgets: dict[str, float] = {}
        self._lock = path_lock(self._path)
        # Constructor intentionally performs no filesystem reads or writes.

    def grant_consent(self) -> None:
        """Grant session-only consent, then load the encrypted store."""
        with self._lock:
            if self._consent:
                return
            protector = self._protector
            if protector is None:
                try:
                    from modules.foundation.local_protection import WindowsDpapiProtector
                    protector = WindowsDpapiProtector()
                except Exception as exc:
                    raise FinancePrivacyError(
                        "الخزنة المالية تتطلب Windows DPAPI أو موفر حماية معتمد؛ لم يتم فتح البيانات."
                    ) from exc
            if not callable(getattr(protector, "protect", None)) or not callable(
                getattr(protector, "unprotect", None)
            ):
                raise FinancePrivacyError("موفر التشفير غير صالح.")
            previous_protector = self._protector
            self._protector = protector
            try:
                if has_reparse_component(self._path):
                    raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
                self._dir.mkdir(parents=True, exist_ok=True)
                if has_reparse_component(self._path):
                    raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
                self._load()
            except Exception:
                self._protector = previous_protector
                raise
            self._loaded = True
            self._consent = True

    def revoke_consent(self) -> None:
        with self._lock:
            self._consent = False
            self._loaded = False
            self._transactions.clear()
            self._budgets.clear()

    def _require_consent(self) -> None:
        if not self._consent or not self._loaded or self._protector is None:
            raise FinancePrivacyError(
                "الخزنة مقفولة. يلزم منح موافقة صريحة في هذه الجلسة قبل القراءة أو الكتابة."
            )

    def _load(self) -> None:
        if has_reparse_component(self._path):
            raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        if not self._path.exists():
            self._transactions = []
            self._budgets = {}
            return
        try:
            size = self._path.stat().st_size
            if size <= 0 or size > MAX_STORE_BYTES:
                raise FinancePrivacyError("حجم ملف الخزنة غير صالح أو تجاوز الحد الآمن.")
            ciphertext = self._path.read_bytes()
            plaintext = self._protector.unprotect(ciphertext)
            if not isinstance(plaintext, bytes) or len(plaintext) > MAX_STORE_BYTES:
                raise FinancePrivacyError("فك تشفير الخزنة أعاد بيانات غير صالحة.")
            loaded = json.loads(plaintext.decode("utf-8"))
        except FinancePrivacyError:
            raise
        except Exception as exc:
            raise FinancePrivacyError(
                "تعذر فك تشفير الخزنة أو قراءة بياناتها؛ لم يتم إنشاء ملف بديل."
            ) from exc
        if not isinstance(loaded, dict):
            raise FinancePrivacyError("بنية الخزنة المالية غير صالحة.")
        transactions = loaded.get("transactions")
        budgets = loaded.get("budgets")
        if not isinstance(transactions, list) or not isinstance(budgets, dict):
            raise FinancePrivacyError("بنية معاملات أو ميزانيات الخزنة غير صالحة.")
        if len(transactions) > MAX_TRANSACTIONS:
            raise FinancePrivacyError("عدد الحركات المالية تجاوز الحد الآمن.")
        clean_transactions = []
        seen_transaction_ids: set[str] = set()
        for item in transactions:
            if not isinstance(item, dict):
                raise FinancePrivacyError("تحتوي الخزنة على حركة مالية غير صالحة.")
            try:
                amount = _positive_money(item.get("amount"), "المبلغ المحفوظ")
                kind = item.get("kind")
                category = _safe_text(item.get("category"), 60)
                day = datetime.strptime(str(item.get("day")), "%Y-%m-%d").date().isoformat()
                if kind not in ("income", "expense"):
                    raise FinanceError("نوع الحركة المحفوظ غير صالح.")
                note = str(item.get("note", "") or "")
                item_id = item.get("id")
                if (
                    len(note) > 200 or not isinstance(item_id, str)
                    or not item_id.startswith("T-") or len(item_id) > 40
                    or item_id in seen_transaction_ids
                ):
                    raise FinanceError("معرّف أو ملاحظة الحركة المحفوظة غير صالحة أو مكرر.")
                seen_transaction_ids.add(item_id)
                clean_transactions.append({
                    "id": item_id, "amount": amount, "kind": kind,
                    "category": category, "note": note, "day": day,
                })
            except Exception as exc:
                raise FinancePrivacyError("تحتوي الخزنة على سجل مالي غير صالح.") from exc
        clean_budgets = {}
        for category, limit in budgets.items():
            clean_category = _safe_text(category, 60)
            if clean_category in clean_budgets:
                raise FinancePrivacyError("تحتوي الخزنة على فئات ميزانية مكررة بعد التنظيف.")
            clean_budgets[clean_category] = _positive_money(limit, "حد الميزانية المحفوظ")
        self._transactions = clean_transactions
        self._budgets = clean_budgets

    def _save(self) -> None:
        self._require_consent()
        if len(self._transactions) > MAX_TRANSACTIONS:
            raise FinanceError("تم بلوغ الحد الأقصى للحركات المالية.")
        payload = {
            "version": 1,
            "transactions": self._transactions,
            "budgets": self._budgets,
        }
        plaintext = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ciphertext = self._protector.protect(plaintext)
        if not isinstance(ciphertext, bytes) or not ciphertext or len(ciphertext) > MAX_STORE_BYTES:
            raise FinancePrivacyError("موفر التشفير أعاد بيانات غير صالحة.")
        if has_reparse_component(self._path):
            raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        tmp = self._dir / f".finance-vault-{uuid.uuid4().hex}.tmp"
        try:
            with tmp.open("xb") as stream:
                stream.write(ciphertext)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(self._path):
                raise FinancePrivacyError("مسار الخزنة يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
            os.replace(tmp, self._path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def add_transaction(
        self,
        amount: float,
        *,
        kind: str,
        category: str,
        note: str = "",
    ) -> dict[str, Any]:
        with self._lock:
            self._require_consent()
            self._load()
            clean_amount = _positive_money(amount, "المبلغ")
            if kind not in ("income", "expense"):
                raise FinanceError("نوع الحركة يجب أن يكون income أو expense")
            if len(self._transactions) >= MAX_TRANSACTIONS:
                raise FinanceError("تم بلوغ الحد الأقصى للحركات المالية.")
            clean_category = _safe_text(category, 60)
            clean_note = " ".join(str(note or "").split())
            if len(clean_note) > 200:
                raise FinanceError("الملاحظة لا تتجاوز 200 حرف.")
            entry = {
                "id": "T-" + uuid.uuid4().hex[:12],
                "amount": clean_amount,
                "kind": kind,
                "category": clean_category,
                "note": clean_note,
                "day": self._clock().isoformat(),
            }
            self._transactions.append(entry)
            try:
                self._save()
            except Exception:
                self._transactions.pop()
                raise
            return dict(entry)

    @staticmethod
    def _validate_month(month: str) -> str:
        if not isinstance(month, str):
            raise FinanceError("صيغة الشهر يجب أن تكون YYYY-MM")
        try:
            parsed = datetime.strptime(month, "%Y-%m")
        except ValueError as exc:
            raise FinanceError("صيغة الشهر يجب أن تكون YYYY-MM") from exc
        if parsed.strftime("%Y-%m") != month:
            raise FinanceError("صيغة الشهر يجب أن تكون YYYY-MM")
        return month

    def list_transactions(self, *, month: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            self._require_consent()
            self._load()
            if month is None:
                rows = self._transactions
            else:
                clean_month = self._validate_month(month)
                rows = [item for item in self._transactions if item["day"][:7] == clean_month]
            return [dict(item) for item in rows]

    def set_budget(self, category: str, monthly_limit: float) -> dict[str, Any]:
        with self._lock:
            self._require_consent()
            self._load()
            clean = _safe_text(category, 60)
            limit = _positive_money(monthly_limit, "حد الميزانية")
            had_previous = clean in self._budgets
            previous_limit = self._budgets.get(clean)
            self._budgets[clean] = limit
            try:
                self._save()
            except Exception:
                if had_previous:
                    self._budgets[clean] = previous_limit
                else:
                    self._budgets.pop(clean, None)
                raise
            return {"category": clean, "monthly_limit": limit}

    def monthly_report(self, month: str) -> dict[str, Any]:
        with self._lock:
            self._require_consent()
            self._load()
            clean_month = self._validate_month(month)
            rows = self.list_transactions(month=clean_month)
            income = round(sum(t["amount"] for t in rows if t["kind"] == "income"), 2)
            expense = round(sum(t["amount"] for t in rows if t["kind"] == "expense"), 2)
            by_category: dict[str, float] = {}
            for item in rows:
                if item["kind"] == "expense":
                    by_category[item["category"]] = round(
                        by_category.get(item["category"], 0.0) + item["amount"], 2
                    )
            budgets_status = []
            for category, limit in sorted(self._budgets.items()):
                spent = by_category.get(category, 0.0)
                budgets_status.append({
                    "category": category, "limit": limit, "spent": spent, "over": spent > limit,
                })
            return {
                "month": clean_month, "transactions": len(rows),
                "income": income, "expense": expense, "net": round(income - expense, 2),
                "by_category": dict(sorted(by_category.items())), "budgets": budgets_status,
            }

    def report_text(self, month: str) -> str:
        with self._lock:
            report = self.monthly_report(month)
            lines = [f"الخزنة المالية — تقرير {month} (محلي ومشفّر)"]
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
