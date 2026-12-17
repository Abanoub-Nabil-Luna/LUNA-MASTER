# -*- coding: utf-8 -*-
"""اختبارات النسخ الاحتياطي والاستعادة (نظام #21) — بلا شبكة.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_backups.py -q
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_backups import (  # noqa: E402
    BackupError,
    create_backup,
    delete_backup,
    list_backups,
    restore_backup,
)


@pytest.fixture()
def world(tmp_path):
    """بيئة: مصدران نصيان حقيقيان تحت base."""
    base = tmp_path / "base"
    (base / "uploads").mkdir(parents=True)
    (base / "notifications").mkdir(parents=True)
    uploads_index = base / "uploads" / "uploads.jsonl"
    notif_index = base / "notifications" / "notifications.jsonl"
    uploads_index.write_text('{"id": "a" * 32, "mime": "image/jpeg"}\n', encoding="utf-8")
    notif_index.write_text('{"id": "b" * 32, "title": "تذكير"}\n', encoding="utf-8")
    return {
        "base": base,
        "sources": {
            "uploads/uploads.jsonl": uploads_index,
            "notifications/notifications.jsonl": notif_index,
        },
        "uploads_index": uploads_index,
        "notif_index": notif_index,
    }


def test_create_and_list_backup(world):
    result = create_backup(world["base"], world["sources"], label="قبل تحديث")
    assert result["files"] == 2
    assert result["label"] == "قبل تحديث"
    rows = list_backups(world["base"])
    assert len(rows) == 1
    assert rows[0]["files"] == 2
    assert rows[0]["label"] == "قبل تحديث"
    assert rows[0]["file"].endswith(".json")


def test_restore_roundtrip(world):
    create_backup(world["base"], world["sources"])
    # دمّر المصدرين ثم استعد.
    world["uploads_index"].unlink()
    world["notif_index"].write_text("corrupted", encoding="utf-8")
    row = list_backups(world["base"])[0]
    restored = restore_backup(world["base"], row["file"])
    # الترتيب = ترتيب الإدراج في sources (uploads ثم notifications).
    assert restored["restored"] == ["uploads/uploads.jsonl", "notifications/notifications.jsonl"]
    assert '"mime": "image/jpeg"' in world["uploads_index"].read_text(encoding="utf-8")
    assert "تذكير" in world["notif_index"].read_text(encoding="utf-8")


def test_create_rejects_missing_source(world, tmp_path):
    sources = dict(world["sources"])
    sources["ghost.txt"] = tmp_path / "ghost.txt"
    with pytest.raises(BackupError):
        create_backup(world["base"], sources)


def test_create_rejects_unsafe_names(world, tmp_path):
    ghost = tmp_path / "evil.txt"
    ghost.write_text("x", encoding="utf-8")
    with pytest.raises(BackupError):
        create_backup(world["base"], {"../evil.txt": ghost})
    with pytest.raises(BackupError):
        create_backup(world["base"], {"a/b c*d": ghost})


def test_create_rejects_oversize(world, tmp_path):
    big = tmp_path / "big.jsonl"
    big.write_text("ن" * (2 * 1024 * 1024 + 1), encoding="utf-8")
    with pytest.raises(BackupError):
        create_backup(world["base"], {"big.jsonl": big})


def test_create_rejects_empty_sources(world):
    with pytest.raises(BackupError):
        create_backup(world["base"], {})


def test_quota_rotates_oldest(world):
    for i in range(22):
        create_backup(world["base"], world["sources"], label="ج" + str(i))
    rows = list_backups(world["base"])
    assert len(rows) == 20  # الأحدث فقط


def test_restore_validates_name(world):
    with pytest.raises(BackupError):
        restore_backup(world["base"], "not-a-backup.json")
    with pytest.raises(BackupError):
        restore_backup(world["base"], "../../etc/passwd")


def test_restore_rejects_unknown_schema(world):
    create_backup(world["base"], world["sources"])
    row = list_backups(world["base"])[0]
    path = world["base"] / "companion-backups" / row["file"]
    data = json.loads(path.read_text(encoding="utf-8"))
    data["schema"] = 99
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(BackupError):
        restore_backup(world["base"], row["file"])


def test_restore_rejects_unsafe_inner_names(world):
    create_backup(world["base"], world["sources"])
    row = list_backups(world["base"])[0]
    path = world["base"] / "companion-backups" / row["file"]
    data = json.loads(path.read_text(encoding="utf-8"))
    data["files"][0]["name"] = "../../escape.txt"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(BackupError):
        restore_backup(world["base"], row["file"])


def test_delete_backup(world):
    create_backup(world["base"], world["sources"])
    row = list_backups(world["base"])[0]
    assert delete_backup(world["base"], row["file"]) is True
    assert delete_backup(world["base"], row["file"]) is False
    assert list_backups(world["base"]) == []


def test_list_tolerates_corrupt_files(world):
    create_backup(world["base"], world["sources"])
    junk = world["base"] / "companion-backups" / "backup-20990101T000000Z-deadbeef.json"
    junk.write_text("{broken", encoding="utf-8")
    rows = list_backups(world["base"])
    # التالف يُتخطى؛ السليم يظهر أولا (فرز بالاسم: 2099 > الحالي؟ عكسه).
    assert any(r["file"].endswith("deadbeef.json") is False for r in rows)
    assert all("deadbeef" not in r["file"] for r in rows)


def test_label_is_sanitized_and_capped(world):
    result = create_backup(world["base"], world["sources"], label="  وسم   طويل  " + "ن" * 100)
    # "وسم طويل " = 9 محارف، ثم 31 نونًا حتى حد 40.
    assert result["label"] == "وسم طويل " + "ن" * 31
