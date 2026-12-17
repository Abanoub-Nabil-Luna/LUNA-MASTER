# -*- coding: utf-8 -*-
"""اختبارات الصيانة الدورية (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_prune.py -q
"""
import base64
import datetime
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_uploads import LinkUploadStore  # noqa: E402
from loky_link_prune import parse_saved_at, prune_store  # noqa: E402

JPEG = b"\xff\xd8\xff" + b"J" * 40


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def make_store(tmp_path):
    return LinkUploadStore(tmp_path / "uploads")


def iso(dt: datetime.datetime) -> str:
    return dt.isoformat()


def test_parse_saved_at_tolerant():
    good = datetime.datetime(2030, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)
    assert parse_saved_at(iso(good)) is not None
    assert parse_saved_at("2030-01-02T03:04:05Z") is not None
    assert parse_saved_at("") is None
    assert parse_saved_at("not a date") is None
    assert parse_saved_at(None) is None
    assert parse_saved_at("2030-13-99T99:99:99") is None


def test_prune_removes_old_files_only(tmp_path):
    store = make_store(tmp_path)
    moment = datetime.datetime.now(datetime.timezone.utc)
    old = store.save(b64(JPEG), "image/jpeg", "قديم")
    new = store.save(b64(JPEG), "image/jpeg", "جديد")
    # نمهر saved_at في الفهرس يدويًا لمحاكاة الزمن.
    _rewrite_with_times(store, {"قديم": iso(moment - datetime.timedelta(days=40)),
                                "جديد": iso(moment - datetime.timedelta(days=1))})
    report = prune_store(store, max_age_days=30, now=moment)
    assert report["deleted_files"] == 1
    assert report["kept_young"] == 1
    # الملف القديم اختفى والجديد باق.
    assert not (store.files / (old["id"] + ".jpg")).exists()
    assert (store.files / (new["id"] + ".jpg")).exists()
    # الفهرس مضغوط بسطر واحد.
    assert report["index_lines_after"] == 1


def test_prune_drops_corrupt_and_duplicate_lines(tmp_path):
    store = make_store(tmp_path)
    moment = datetime.datetime.now(datetime.timezone.utc)
    keep = store.save(b64(JPEG), "image/jpeg")
    with open(store.index, "a", encoding="utf-8") as handle:
        handle.write("{broken\n")
        handle.write(json.dumps({"id": "nothex", "saved_at": iso(moment)} ) + "\n")
        # سطر مكرر للسليم.
        first_line = json.dumps(json.loads(
            [l for l in store.index.read_text(encoding="utf-8").splitlines() if keep["id"] in l][0]
        ), ensure_ascii=False, sort_keys=True)
        handle.write(first_line + "\n")
    report = prune_store(store, max_age_days=30, now=moment)
    assert report["corrupt_lines"] >= 1
    assert report["index_lines_after"] == 1


def test_prune_without_saved_at_removes_index_only(tmp_path):
    store = make_store(tmp_path)
    row = store.save(b64(JPEG), "image/jpeg")
    lines = [l for l in store.index.read_text(encoding="utf-8").splitlines() if l.strip()]
    edited = [json.dumps({**json.loads(l), "saved_at": ""}, ensure_ascii=False) for l in lines]
    store.index.write_text("\n".join(edited) + "\n", encoding="utf-8")
    report = prune_store(store, max_age_days=1)
    assert report["corrupt_lines"] == 1
    # الملف لم يُمس (أمان: لا حذف لما لا نفهمه).
    assert (store.files / (row["id"] + ".jpg")).exists()
    assert report["index_lines_after"] == 0


def test_prune_empty_store_is_noop(tmp_path):
    store = make_store(tmp_path)
    report = prune_store(store, max_age_days=1)
    assert report["deleted_files"] == 0
    assert report["index_lines_after"] == 0


def test_prune_missing_files_counted(tmp_path):
    store = make_store(tmp_path)
    moment = datetime.datetime.now(datetime.timezone.utc)
    row = store.save(b64(JPEG), "image/jpeg")
    _rewrite_with_times(store, {"": iso(moment - datetime.timedelta(days=60))})
    (store.files / (row["id"] + ".jpg")).unlink()
    report = prune_store(store, max_age_days=30, now=moment)
    assert report["missing_files"] == 1
    assert report["deleted_files"] == 0


def test_prune_rejects_nonpositive_age(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ValueError):
        prune_store(store, max_age_days=0)


def _rewrite_with_times(store, name_to_time: dict):
    """إعادة كتابة فهرس المخزن بأزمنة محددة حسب الاسم."""
    lines = [l for l in store.index.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [json.loads(l) for l in lines]
    for row in rows:
        name = row.get("name", "")
        if name in name_to_time:
            row["saved_at"] = name_to_time[name]
    store.index.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows) + "\n",
        encoding="utf-8",
    )
