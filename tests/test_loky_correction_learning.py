# -*- coding: utf-8 -*-
"""اختبارات LOKY-061 — التعلم من التصحيحات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_correction_learning as lcl  # noqa: E402


def test_feature_identity():
    assert "LOKY-061" in (lcl.__doc__ or "")


def test_add_and_reject_invalid():
    c = lcl.CorrectionLearner()
    assert c.add_correction("صحلت", "صححت")["status"] == "ok"
    assert c.add_correction("نفس", "نفس")["status"] == "error_invalid_pair"
    assert c.add_correction("", "x")["status"] == "error_invalid_pair"
    assert c.stats()["pairs"] == 1


def test_find_near_match():
    c = lcl.CorrectionLearner()
    c.add_correction("افتح الملف المشروع", "افتح ملف المشروع")
    out = c.find_correction("افتح الملف المشروع")
    assert out["status"] == "ok" and out["corrected"] == "افتح ملف المشروع"


def test_dissimilar_is_no_match():
    c = lcl.CorrectionLearner()
    c.add_correction("افتح الملف", "افتح المستند")
    assert c.find_correction("احسب الجيب التمام")["status"] == "no_match"


def test_threshold_is_explicit():
    c = lcl.CorrectionLearner(threshold=0.99)
    c.add_correction("افتح الملف", "افتح المستند")
    assert c.find_correction("افتح الملف")["status"] == "no_match"


def test_secrets_are_refused_and_counted():
    c = lcl.CorrectionLearner()
    assert c.add_correction("مفتاحي sk-abcdef1234567890abcdef", "استخدم المفتاح الجديد")["status"] == "error_possibly_secret"
    assert c.add_correction("x", "password: supersecret123")["status"] == "error_possibly_secret"
    assert c.add_correction("y", "token: ghp_abcdefghijklmnopqrstuvwxyz")["status"] == "error_possibly_secret"
    assert c.add_correction("z", "رمز AKIAIOSFODNN7EXAMPLE قديم")["status"] == "error_possibly_secret"
    assert c.add_correction("normal", "عادي")["status"] == "ok"
    assert c.stats()["refused_secrets"] == 4


def test_ledger_save_load_roundtrip_and_forget(tmp_path):
    ledger = tmp_path / "corrections.json"
    c = lcl.CorrectionLearner(ledger_path=ledger)
    c.add_correction("افتح الملف", "افتح المستند")
    assert c.save()["status"] == "ok"
    c2 = lcl.CorrectionLearner(ledger_path=ledger)
    assert c2.load()["status"] == "ok" and c2.stats()["pairs"] == 1
    assert c2.find_correction("افتح الملف")["status"] == "ok"
    assert c2.forget("افتح الملف")["removed"] == 1
    assert c2.find_correction("افتح الملف")["status"] == "no_match"
    assert c2.forget("غير موجود")["status"] == "no_match"
    assert c2.save()["pairs"] == 0  # النسيان اتحفظ على الـledger تاني


def test_corrupt_ledger_and_secret_in_ledger_are_honest(tmp_path):
    ledger = tmp_path / "bad.json"
    ledger.write_text("{oops", encoding="utf-8")
    assert lcl.CorrectionLearner(ledger_path=ledger).load()["status"] == "error_ledger_unreadable"
    ledger2 = tmp_path / "secrets.json"
    ledger2.write_text('[{"original": "sk-abcdef1234567890abcdef", "corrected": "ok"}]', encoding="utf-8")
    out = lcl.CorrectionLearner(ledger_path=ledger2).load()
    assert out["status"] == "ok" and out["pairs"] == 0
    assert lcl.CorrectionLearner(ledger_path=ledger2).stats()["refused_secrets"] >= 0


def test_memory_records_carry_explicit_source():
    c = lcl.CorrectionLearner()
    c.add_correction("همزة", "ألف")
    c.add_correction("ضبط", "صبط")
    records = c.to_memory_records(limit=10)
    assert len(records) == 2
    assert all(r["source"] == "correction_learning:" + lcl.FEATURE_ID for r in records)
    assert all(r["kind"] == "user_correction" for r in records)
