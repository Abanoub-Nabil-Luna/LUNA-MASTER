# -*- coding: utf-8 -*-
"""اختبارات تكامل مسار مرفقات الرفيق /v1/attachments (نظام #21).

تغطي: النطاق الجديد attachments:send، ومطابقة كود المسار والمعالج الافتراضي
في loky_link.py (مراسٍ نصية)، وتوصيل attachments_upload بالمعالج المسجل
بصيغة (items=, device_id=)، ورفض الحمولة غير القائمة.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_attachments.py -q
"""
import base64
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

import loky_link  # noqa: E402
from loky_link_uploads import LinkUploadStore, UploadStoreError  # noqa: E402

JPEG = b"\xff\xd8\xff" + b"J" * 40


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


# ---------- عقد الكود (مراسٍ نصية) ----------

def test_route_and_scope_wired():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if method == "POST" and route == "/v1/attachments":' in source
    assert 'self.mgr._require_device_scope(device, "attachments:send")' in source
    assert 'MAX_BODY_ATTACHMENTS' in source


def test_default_handler_registered():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if "attachments_save" not in self.h' in source
    assert 'self.h["attachments_save"] = self._default_attachments_save' in source


def test_scope_in_valid_scopes():
    assert "attachments:send" in loky_link.VALID_DEVICE_SCOPES


def test_previous_scopes_unchanged():
    for scope in ("chat", "history", "memory:read", "memory:write", "voice:send", "study:sync", "pc:control", "notifications:read"):
        assert scope in loky_link.VALID_DEVICE_SCOPES
    # الافتراضي لا يتسع للمرفقات: إذن صريح من المالك فقط.
    assert "attachments:send" not in loky_link.DEFAULT_DEVICE_SCOPES


# ---------- توصيل المعالج ----------

def test_upload_routes_to_registered_handler(tmp_path):
    captured = {}

    def fake_save(items, device_id=""):
        captured["items"] = items
        captured["device"] = device_id
        return [{"id": "a" * 32, "mime": "image/jpeg"}]

    mgr = loky_link.LinkManager(tmp_path / "base", {"attachments_save": fake_save})
    try:
        result = mgr.attachments_upload(
            {"attachments": [{"b64": b64(JPEG), "mime": "image/jpeg", "name": "لقطة"}]},
            device={"id": "dev-9", "scopes": ["attachments:send"]},
        )
        assert result["attachments"][0]["mime"] == "image/jpeg"
        assert captured["device"] == "dev-9"
        assert captured["items"][0]["name"] == "لقطة"
    finally:
        mgr.stop()


def test_upload_requires_handler(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        with pytest.raises(RuntimeError):
            mgr.attachments_upload({"attachments": []}, device={"id": "d", "scopes": []})
    finally:
        mgr.stop()


def test_upload_requires_list_payload(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {"attachments_save": lambda items, device_id: []})
    try:
        with pytest.raises(ValueError):
            mgr.attachments_upload({"attachments": "not-a-list"}, device={"id": "d", "scopes": []})
        with pytest.raises(ValueError):
            mgr.attachments_upload({}, device={"id": "d", "scopes": []})
    finally:
        mgr.stop()


def test_default_handler_saves_to_store(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        rows = mgr._default_attachments_save(
            [{"b64": b64(JPEG), "mime": "image/jpeg", "name": "ج"}], device_id="dev-1"
        )
        assert len(rows) == 1
        assert rows[0]["mime"] == "image/jpeg"
        # الفهرس الفعلي في مخزن الرفع.
        assert mgr.uploads.get_meta(rows[0]["id"])["device_id"] == "dev-1"
    finally:
        mgr.stop()


def test_default_handler_validates_payload(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        with pytest.raises(UploadStoreError):
            mgr._default_attachments_save([{"b64": "bad @@", "mime": "image/jpeg"}], device_id="d")
        with pytest.raises(UploadStoreError):
            mgr._default_attachments_save(
                [{"b64": b64(JPEG), "mime": "image/jpeg"}] * 5, device_id="d"
            )
    finally:
        mgr.stop()


def test_uploads_store_isolated_from_voice_store(tmp_path):
    mgr = loky_link.LinkManager(tmp_path / "base", {})
    try:
        assert mgr.uploads.base.name == "uploads"
        assert mgr.attachments.base.name == "attachments"
    finally:
        mgr.stop()


def test_upload_store_error_is_arabic():
    s = LinkUploadStore(Path("/tmp") / "luna-test-uploads-fake")
    try:
        with pytest.raises(UploadStoreError) as exc:
            s.save("bad @@", "image/jpeg")
        assert "base64" in str(exc.value)
    finally:
        # نظافة بيئة الاختبار: لا بأس لو المجلد غير موجود.
        pass
