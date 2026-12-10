# -*- coding: utf-8 -*-
"""اختبارات LOKY-142 — مركز التحكم في البيانات (بلا حذف فعلي)."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_data_control as ldc  # noqa: E402


def make_center():
    exported, deleted = [], []
    center = ldc.DataControlCenter(
        export_executor=lambda cats: (exported.append(cats), "تم التصدير")[1],
        delete_executor=lambda cats: (deleted.append(cats), "تم الحذف")[1],
    )
    center.register_category(ldc.DataCategory("mem", "الذاكرة الموحدة", "قاعدة محلية", contains_personal=True))
    center.register_category(ldc.DataCategory("logs", "السجلات", "ملفات سجلات", contains_personal=False))
    center.register_category(ldc.DataCategory("keys", "المفاتيح", "مخزن محمي", exportable=False))
    return center, exported, deleted


def test_feature_identity():
    assert "LOKY-142" in (ldc.__doc__ or "")


def test_inventory_lists_personal_flags():
    c, _, _ = make_center()
    inv = c.inventory()
    assert len(inv) == 3
    mem = next(x for x in inv if x["id"] == "mem")
    assert mem["personal"] is True


def test_export_manifest_and_execution():
    c, exported, _ = make_center()
    m = c.export_manifest(["mem", "logs"])
    assert m["includes_personal"] is True
    assert c.export(["logs"]) == "تم التصدير"
    assert exported == [["logs"]]


def test_export_rejects_unknown_and_protected():
    c, _, _ = make_center()
    try:
        c.export_manifest(["شبح"])
        assert False
    except ValueError:
        pass
    try:
        c.export_manifest(["keys"])
        assert False
    except ValueError:
        pass


def test_deletion_requires_explicit_confirmation():
    c, _, deleted = make_center()
    c.create_deletion_plan("d1", ["logs"])
    try:
        c.execute_deletion("d1", "")
        assert False
    except ValueError:
        pass
    c.confirm_deletion("d1", "أنا أبانوب، أحذف السجلات")
    assert c.execute_deletion("d1", "أنا أبانوب، أحذف السجلات") == "تم الحذف"
    assert deleted == [["logs"]]


def test_unconfirmed_plan_cannot_execute():
    c, _, deleted = make_center()
    c.create_deletion_plan("d1", ["logs"])
    try:
        c.execute_deletion("d1", "رمز")
        assert False
    except ValueError:
        pass
    assert deleted == []


def test_dry_run_touches_nothing():
    c, _, deleted = make_center()
    c.create_deletion_plan("d1", ["mem"])
    r = c.dry_run_deletion("d1")
    assert r["would_delete"] == ["mem"] and r["executed"] is False
    assert deleted == [] and "لم يُحذف شيء" in r["note"]


def test_double_execution_rejected():
    c, _, _ = make_center()
    c.create_deletion_plan("d1", ["logs"])
    c.confirm_deletion("d1", "رمز تأكيد")
    c.execute_deletion("d1", "رمز تأكيد")
    try:
        c.execute_deletion("d1", "رمز تأكيد")
        assert False
    except ValueError:
        pass


def test_plan_with_unknown_category_rejected():
    c, _, _ = make_center()
    try:
        c.create_deletion_plan("d9", ["شبح"])
        assert False
    except ValueError:
        pass
