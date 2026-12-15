# -*- coding: utf-8 -*-
"""اختبارات الخزنة المالية (النظام 20): عزل خصوصية محلي من اليوم الأول."""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
import pytest

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_finance_vault import FEATURE_ID, FinanceError, FinancePrivacyError, FinanceVault  # noqa: E402


class FakeProtector:
    """Explicit test-only envelope; production never uses this protector."""
    def protect(self, plaintext: bytes) -> bytes:
        return b"TEST-ENVELOPE:" + plaintext[::-1]

    def unprotect(self, ciphertext: bytes) -> bytes:
        prefix = b"TEST-ENVELOPE:"
        if not ciphertext.startswith(prefix):
            raise ValueError("invalid test envelope")
        return ciphertext[len(prefix):][::-1]


def _clock():
    return date(2026, 12, 15)


def _make(tmp_path, *, consent=True):
    vault = FinanceVault(tmp_path, clock=_clock, protector=FakeProtector())
    if consent:
        vault.grant_consent()
    return vault


def test_feature_id_matches_system_20():
    assert FEATURE_ID == "LOKY-020"


def test_no_consent_blocks_everything_and_writes_nothing(tmp_path):
    vault = _make(tmp_path, consent=False)
    try:
        vault.add_transaction(100, kind="expense", category="طعام")
        raise AssertionError("يجب رفض الكتابة قبل الموافقة")
    except FinancePrivacyError:
        pass
    try:
        vault.list_transactions()
        raise AssertionError("يجب رفض القراءة قبل الموافقة")
    except FinancePrivacyError:
        pass
    assert not (tmp_path / "finance_private" / "finance_vault.dpapi").exists()


def test_data_lives_in_isolated_private_folder(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(50, kind="expense", category="طعام")
    private = tmp_path / "finance_private" / "finance_vault.dpapi"
    assert private.exists()
    assert not (tmp_path / "finance_vault.json").exists()
    raw = private.read_bytes()
    assert raw.startswith(b"TEST-ENVELOPE:")
    assert b'"transactions"' not in raw


def test_add_transaction_validations(tmp_path):
    vault = _make(tmp_path)
    for amount in (0, -5, "خمسين", True):
        try:
            vault.add_transaction(amount, kind="expense", category="طعام")
            raise AssertionError(f"يجب رفض مبلغ {amount!r}")
        except FinanceError:
            pass
    try:
        vault.add_transaction(10, kind="transfer", category="طعام")
        raise AssertionError("يجب رفض نوع غير معروف")
    except FinanceError:
        pass


def test_monthly_report_aggregates_correctly(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(3000, kind="income", category="راتب")
    vault.add_transaction(120.5, kind="expense", category="طعام")
    vault.add_transaction(79.5, kind="expense", category="طعام")
    vault.add_transaction(200, kind="expense", category="نقل")
    report = vault.monthly_report("2026-12")
    assert report["income"] == 3000
    assert report["expense"] == 400
    assert report["net"] == 2600
    assert report["by_category"] == {"نقل": 200, "طعام": 200}
    assert report["transactions"] == 4


def test_monthly_report_honest_on_empty_month(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(100, kind="income", category="راتب")
    report = vault.monthly_report("2026-11")
    assert report["transactions"] == 0 and report["income"] == 0
    assert "لا حركات مالية هذا الشهر" in vault.report_text("2026-11")


def test_month_format_validation(tmp_path):
    vault = _make(tmp_path)
    for bad in ("2026-12-01", "ديسمبر", "202612"):
        try:
            vault.monthly_report(bad)
            raise AssertionError(f"يجب رفض صيغة شهر {bad!r}")
        except FinanceError:
            pass


def test_budget_overshoot_is_flagged(tmp_path):
    vault = _make(tmp_path)
    vault.set_budget("طعام", 150)
    vault.add_transaction(120, kind="expense", category="طعام")
    ok = vault.monthly_report("2026-12")["budgets"][0]
    assert ok["over"] is False
    vault.add_transaction(60, kind="expense", category="طعام")
    over = vault.monthly_report("2026-12")["budgets"][0]
    assert over["spent"] == 180 and over["over"] is True
    assert "تجاوز الميزانية!" in vault.report_text("2026-12")


def test_month_filter_in_listing(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(100, kind="income", category="راتب")  # 2026-12
    rows = vault.list_transactions(month="2026-12")
    assert len(rows) == 1
    assert vault.list_transactions(month="2026-01") == []


def test_persistence_and_consent_revoke(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(75, kind="expense", category="كتب")
    reopened = _make(tmp_path)
    assert reopened.list_transactions()[0]["category"] == "كتب"
    reopened.revoke_consent()
    try:
        reopened.add_transaction(1, kind="expense", category="طعام")
        raise AssertionError("يجب رفض الكتابة بعد سحب الموافقة")
    except FinancePrivacyError:
        pass


def test_constructor_does_not_read_financial_data_before_consent(tmp_path):
    class CountingProtector(FakeProtector):
        calls = 0
        def unprotect(self, ciphertext):
            self.calls += 1
            return super().unprotect(ciphertext)

    protector = CountingProtector()
    _make(tmp_path).add_transaction(10, kind="expense", category="hidden")
    unopened = FinanceVault(tmp_path, clock=_clock, protector=protector)
    assert protector.calls == 0
    with pytest.raises(FinancePrivacyError):
        unopened.list_transactions()
    assert protector.calls == 0
    unopened.grant_consent()
    assert protector.calls == 1


def test_finance_vault_refuses_plaintext_and_corrupt_ciphertext(tmp_path):
    private = tmp_path / "finance_private"
    private.mkdir()
    (private / "finance_vault.dpapi").write_text(
        '{"transactions":[{"amount":10}],"budgets":{}}', encoding="utf-8"
    )
    vault = FinanceVault(tmp_path, clock=_clock, protector=FakeProtector())
    with pytest.raises(FinancePrivacyError):
        vault.grant_consent()
    assert (private / "finance_vault.dpapi").read_text(encoding="utf-8").startswith("{")
    

def test_finance_amount_and_month_validation_reject_non_finite_values(tmp_path):
    vault = _make(tmp_path)
    for amount in (float("nan"), float("inf"), float("-inf"), True, 1e30):
        with pytest.raises(FinanceError):
            vault.add_transaction(amount, kind="expense", category="طعام")
    for amount in (float("nan"), float("inf"), True):
        with pytest.raises(FinanceError):
            vault.set_budget("طعام", amount)
    for month in ("2026-13", "2026-00", "2026-2", "2026-12-01", None):
        with pytest.raises(FinanceError):
            vault.monthly_report(month)


def test_revoking_consent_clears_in_memory_financial_values(tmp_path):
    vault = _make(tmp_path)
    vault.add_transaction(25, kind="expense", category="طعام")
    vault.revoke_consent()
    assert vault._transactions == []
    assert vault._budgets == {}
    with pytest.raises(FinancePrivacyError):
        vault.list_transactions()
    vault.grant_consent()
    assert vault.list_transactions()[0]["amount"] == 25


def test_failed_encrypted_save_rolls_back_transactions_and_budgets(tmp_path):
    vault = _make(tmp_path)

    def fail_save():
        raise OSError("simulated disk failure")

    vault._save = fail_save
    with pytest.raises(OSError):
        vault.add_transaction(25, kind="expense", category="طعام")
    with pytest.raises(OSError):
        vault.set_budget("طعام", 100)

    assert vault._transactions == []
    assert vault._budgets == {}
    assert not (tmp_path / "finance_private" / "finance_vault.dpapi").exists()



def test_corrupt_encrypted_store_rejects_duplicate_transaction_ids(tmp_path):
    import json
    vault = _make(tmp_path)
    entry = vault.add_transaction(10, kind="expense", category="طعام")
    duplicate_payload = {
        "version": 1,
        "transactions": [entry, dict(entry)],
        "budgets": {},
    }
    private = tmp_path / "finance_private" / "finance_vault.dpapi"
    private.write_bytes(vault._protector.protect(
        json.dumps(duplicate_payload, ensure_ascii=False).encode("utf-8")
    ))

    reopened = FinanceVault(tmp_path, clock=_clock, protector=FakeProtector())
    with pytest.raises(FinancePrivacyError):
        reopened.grant_consent()
    assert reopened._consent is False
    assert reopened._loaded is False
    assert reopened._transactions == []


def test_concurrent_finance_writes_are_serialized_and_persisted(tmp_path):
    vault = _make(tmp_path)
    amounts = list(range(1, 33))
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(
            lambda amount: vault.add_transaction(
                amount, kind="expense", category="متفرقات"
            ),
            amounts,
        ))

    rows = vault.list_transactions()
    assert len(rows) == len(amounts)
    assert len({row["id"] for row in rows}) == len(amounts)
    assert sum(row["amount"] for row in rows) == sum(amounts)

    reopened = FinanceVault(tmp_path, clock=_clock, protector=FakeProtector())
    reopened.grant_consent()
    assert len(reopened.list_transactions()) == len(amounts)



def test_finance_vault_rejects_reparse_parent_before_creating_private_store(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    linked_root = tmp_path / "linked-root"
    try:
        linked_root.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are not available in this test environment.")

    vault = FinanceVault(linked_root, clock=_clock, protector=FakeProtector())
    with pytest.raises(FinancePrivacyError, match="رابطًا رمزيًا"):
        vault.grant_consent()
    assert not (outside / "finance_private").exists()



def test_two_finance_vault_instances_preserve_each_others_encrypted_writes(tmp_path):
    first = _make(tmp_path)
    second = _make(tmp_path)

    first.add_transaction(15, kind="expense", category="طعام")
    second.add_transaction(25, kind="expense", category="مواصلات")
    first.set_budget("طعام", 100)
    second.set_budget("مواصلات", 80)

    rows = first.list_transactions()
    assert {item["category"] for item in rows} == {"طعام", "مواصلات"}
    report = second.monthly_report("2026-12")
    assert report["transactions"] == 2
    assert {item["category"] for item in report["budgets"]} == {"طعام", "مواصلات"}
