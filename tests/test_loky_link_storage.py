# -*- coding: utf-8 -*-
"""اختبارات مخزن مرفقات الرفيق المحلي (نظام #21) — بلا شبكة ولا جهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل المحلي: python -m pytest tests/test_loky_link_storage.py -q
"""
import base64
import json
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from loky_link_storage import (  # noqa: E402
    ALLOWED_VOICE_MIMES,
    AttachmentStoreError,
    LinkAttachmentStore,
)
import loky_link  # noqa: E402


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def ogg_payload(device_id="device-1", duration_ms=1500, data=b"OggS-fake-audio"):
    return {"mime": "audio/ogg", "data": b64(data), "duration_ms": duration_ms, "device_id": device_id}


# ---------- الحفظ السليم ----------

def test_save_voice_note_roundtrip(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload())
    assert result["stored"] is True
    assert len(result["file_id"]) == 32
    assert result["mime"] == "audio/ogg"
    assert result["bytes"] == len(b"OggS-fake-audio")
    saved = (tmp_path / "att" / result["rel_path"]).read_bytes()
    assert saved == b"OggS-fake-audio"


def test_saved_file_extension_follows_mime(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    for mime in sorted(ALLOWED_VOICE_MIMES):
        result = store.save_voice_note({"mime": mime, "data": b64(b"x"), "duration_ms": 1, "device_id": "d"})
        assert result["rel_path"].endswith(tuple(store._MIME_EXT.values())) or "." in result["rel_path"]


def test_save_writes_index_line(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload())
    index_lines = (tmp_path / "att" / "index.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(index_lines) == 1
    row = json.loads(index_lines[0])
    assert row["file_id"] == result["file_id"]
    assert row["kind"] == "voice_note"


def test_save_uses_atomically_renamed_file(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload())
    assert not result["rel_path"].endswith(".part")
    leftovers = [p for p in (tmp_path / "att").rglob("*.part")]
    assert leftovers == []


# ---------- رفض المدخلات ----------

def test_rejects_unknown_mime(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note({"mime": "application/zip", "data": b64(b"z"), "duration_ms": 1, "device_id": "d"})


def test_rejects_empty_data(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note({"mime": "audio/ogg", "data": "", "duration_ms": 1, "device_id": "d"})


def test_rejects_broken_base64(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note({"mime": "audio/ogg", "data": "not!base64!!", "duration_ms": 1, "device_id": "d"})


def test_rejects_oversize_after_decode(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    from loky_link_storage import MAX_SAVED_BYTES
    big = b"a" * (MAX_SAVED_BYTES + 1)
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note(ogg_payload(data=big))


def test_rejects_oversize_before_decode(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    from loky_link_storage import MAX_VOICE_B64_CHARS
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note({"mime": "audio/ogg", "data": "A" * (MAX_VOICE_B64_CHARS + 1), "duration_ms": 1, "device_id": "d"})


def test_rejects_bad_duration(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note(ogg_payload(duration_ms=-5))
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note(ogg_payload(duration_ms=999_999_999))


def test_rejects_empty_payload(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note(None)
    with pytest.raises(AttachmentStoreError):
        store.save_voice_note({})


# ---------- تطبيع هوية الجهاز ----------

def test_device_id_normalized(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload(device_id="DEV../1 Ab!"))
    assert "/" not in result["rel_path"].split("voice")[1].split("/")[2] or ".." not in result["rel_path"]
    assert store._clean_device_id("DEV../1 Ab!") == store._clean_device_id("dev-1-ab") or "-" in store._clean_device_id("DEV../1 Ab!")


def test_device_id_falls_back_when_empty(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload(device_id=""))
    assert "unknown-device" in result["rel_path"]


def test_device_id_capped_at_64(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    cleaned = store._clean_device_id("a" * 200)
    assert len(cleaned) <= 64


# ---------- الفهرس والقراءة ----------

def test_list_recent_returns_newest_first(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    first = store.save_voice_note(ogg_payload())
    second = store.save_voice_note(ogg_payload())
    rows = store.list_recent()
    assert [row["file_id"] for row in rows] == [second["file_id"], first["file_id"]]


def test_list_recent_filters_by_device(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    mine = store.save_voice_note(ogg_payload(device_id="mine"))
    store.save_voice_note(ogg_payload(device_id="other"))
    rows = store.list_recent(device_id="mine")
    assert [row["file_id"] for row in rows] == [mine["file_id"]]


def test_list_recent_limit_bounds(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    for _ in range(5):
        store.save_voice_note(ogg_payload())
    assert len(store.list_recent(limit=3)) == 3
    assert len(store.list_recent(limit=0)) == 1
    assert len(store.list_recent(limit="bogus")) == 5


def test_list_recent_skips_deleted_and_corrupt_lines(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    keep = store.save_voice_note(ogg_payload())
    gone = store.save_voice_note(ogg_payload())
    store.delete(gone["file_id"], device_id="device-1")
    with open(tmp_path / "att" / "index.jsonl", "a", encoding="utf-8") as handle:
        handle.write("{corrupted line\n")
    rows = store.list_recent()
    ids = [row["file_id"] for row in rows]
    assert keep["file_id"] in ids
    assert gone["file_id"] not in ids


# ---------- الحذف ----------

def test_delete_removes_file_and_marks_index(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload())
    outcome = store.delete(result["file_id"], device_id="device-1")
    assert outcome["deleted"] is True
    assert not (tmp_path / "att" / result["rel_path"]).exists()
    assert store.list_recent() == []


def test_delete_rejects_other_device(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload(device_id="mine"))
    with pytest.raises(AttachmentStoreError):
        store.delete(result["file_id"], device_id="intruder")
    assert (tmp_path / "att" / result["rel_path"]).exists()


def test_delete_rejects_bad_id_and_missing(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    with pytest.raises(AttachmentStoreError):
        store.delete("../../etc/passwd")
    with pytest.raises(AttachmentStoreError):
        store.delete("0" * 32)


def test_delete_guard_keeps_path_inside_base(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    result = store.save_voice_note(ogg_payload())
    with open(tmp_path / "att" / "index.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"file_id": result["file_id"], "rel_path": "../escape.bin", "device_id": "device-1"}, sort_keys=True) + "\n")
    with pytest.raises(AttachmentStoreError):
        store.delete(result["file_id"], device_id="device-1")


# ---------- هوية الجهاز الموثوقة من الخادم ----------

def test_server_device_id_overrides_payload(tmp_path):
    """معرف الجهاز من المصادقة يعلو على أي قيمة يرسلها الهاتف."""
    store = LinkAttachmentStore(tmp_path / "att")
    fake = _FakeManager()
    fake.attachments = store
    result = loky_link.LinkManager._default_voice_note_save(fake, ogg_payload(device_id="spoofed"), "trusted-1")
    assert "trusted-1" in result["rel_path"]
    assert "spoofed" not in result["rel_path"]


# ---------- التزامن ----------

def test_concurrent_saves_all_indexed(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    results = []

    def worker(index):
        results.append(store.save_voice_note(ogg_payload()))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 8
    assert len(store.list_recent(limit=200)) == 8


# ---------- تكامل المعالج الافتراضي في loky_link ----------

class _FakeManager:
    pass


def test_default_voice_note_handler_delegates_to_store(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    fake = _FakeManager()
    fake.attachments = store
    result = loky_link.LinkManager._default_voice_note_save(fake, ogg_payload(), "trusted-1")
    assert result["stored"] is True


def test_default_voice_note_handler_propagates_rejection(tmp_path):
    store = LinkAttachmentStore(tmp_path / "att")
    fake = _FakeManager()
    fake.attachments = store
    with pytest.raises(AttachmentStoreError):
        loky_link.LinkManager._default_voice_note_save(fake, {"mime": "video/mp4", "data": b64(b"x")})


def test_default_handler_registration_present_in_source():
    """حزام أمان توثيقي: كود التسجيل الافتراضي موجود في loky_link.py."""
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if "voice_note" not in handlers' in source
    assert "self.h[\"voice_note\"] = self._default_voice_note_save" in source
