# -*- coding: utf-8 -*-
"""اختبارات LOKY-076 — إثبات إنجاز المهام بالأدلة."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_task_evidence as lte  # noqa: E402


def test_feature_identity():
    assert "LOKY-076" in (lte.__doc__ or "")


def test_task_without_criteria_rejected():
    try:
        lte.EvidenceLedger().register_task("t1", "بلا معايير", [])
        assert False
    except ValueError:
        pass


def test_evidence_for_unknown_criterion_rejected():
    led = lte.EvidenceLedger()
    led.register_task("t1", "مهمة", ["اختبار ناجح"])
    try:
        led.attach_evidence("t1", "معيار وهمي", "وصف")
        assert False
    except ValueError:
        pass


def test_declare_before_evidence_rejected():
    led = lte.EvidenceLedger()
    led.register_task("t1", "مهمة", ["أ", "ب"])
    led.attach_evidence("t1", "أ", "تم")
    try:
        led.declare_complete("t1")
        assert False
    except ValueError as e:
        assert "ب" in str(e)


def test_full_flow_complete():
    led = lte.EvidenceLedger()
    led.register_task("t1", "نقل الإعدادات", ["اختبار ناجح", "نسخة احتياطية"])
    led.attach_evidence("t1", "اختبار ناجح", "18/18 نجحوا", content="pytest output")
    led.attach_evidence("t1", "نسخة احتياطية", "zip وُجد", content="backup.zip")
    assert led.is_complete("t1") is True
    rep = led.declare_complete("t1")
    assert rep["complete"] is True and len(rep["evidence_by_criterion"]) == 2


def test_double_declare_rejected():
    led = lte.EvidenceLedger()
    led.register_task("t1", "x", ["أ"])
    led.attach_evidence("t1", "أ", "د")
    led.declare_complete("t1")
    try:
        led.declare_complete("t1")
        assert False
    except ValueError:
        pass


def test_sha256_evidence_and_verify():
    led = lte.EvidenceLedger()
    led.register_task("t1", "x", ["أ"])
    ev = led.attach_evidence("t1", "أ", "د", content="نص الأصل")
    assert ev.content_sha256 is not None and len(ev.content_sha256) == 64
    assert led.verify_evidence("t1", 0, "نص الأصل") is True
    assert led.verify_evidence("t1", 0, "نص مغشوش") is False


def test_report_shape():
    led = lte.EvidenceLedger()
    led.register_task("t1", "عنوان", ["أ"])
    led.attach_evidence("t1", "أ", "وصف", content="c")
    rep = led.proof_report("t1")
    assert rep["criteria"] == ["أ"]
    assert rep["evidence_by_criterion"]["أ"][0]["sha256"] is not None
    assert rep["complete"] is False


def test_unknown_task_and_index():
    led = lte.EvidenceLedger()
    try:
        led.attach_evidence("شبح", "أ", "د")
        assert False
    except KeyError:
        pass
    led.register_task("t1", "x", ["أ"])
    led.attach_evidence("t1", "أ", "د", content="c")
    try:
        led.verify_evidence("t1", 5, "c")
        assert False
    except IndexError:
        pass
