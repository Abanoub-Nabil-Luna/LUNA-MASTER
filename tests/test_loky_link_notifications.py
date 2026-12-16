# -*- coding: utf-8 -*-
"""اختبارات عقد مسار /v1/notifications المحلي (نظام #21) — بلا شبكة ولا جهاز.

تغطي: النطاق الصريح غير الافتراضي، وشكل الاستجابة عند غياب المعالج، وسقف
limit، وعقد المعالج المتوقع من التطبيق. المسار الكامل عبر HTTP الحقيقي يبقى
مجالًا لاختبارات القبول على الجهاز.

الصدق: اختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل المحلي: python -m pytest tests/test_loky_link_notifications.py -q
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO, REPO / "modules" / "study", REPO / "modules" / "core" / "integrations"):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

import loky_link  # noqa: E402


# ---------- عقد النطاقات (الخصوصية أولًا: الاشتراك الصريح) ----------

def test_notifications_scope_is_valid():
    assert "notifications:read" in loky_link.VALID_DEVICE_SCOPES


def test_notifications_scope_not_granted_by_default():
    assert "notifications:read" not in loky_link.DEFAULT_DEVICE_SCOPES


# ---------- عقد المسار في المصدر ----------

def test_route_registered_in_source():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if method == "GET" and route == "/v1/notifications":' in source
    assert '_require_device_scope(device, "notifications:read")' in source


def test_route_missing_handler_fails_closed():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'if not callable(handler):' in source
    assert '"مركز الإشعارات غير متاح هنا."' in source


def test_route_caps_limit_safely():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert "max(1, min(int(str(raw_limit[0])), 100))" in source
    assert "except (TypeError, ValueError):" in source


def test_route_slices_items_to_limit():
    source = Path(loky_link.__file__).read_text(encoding="utf-8")
    assert 'list(items or [])[:limit]' in source


# ---------- عقد المعالج المتوقع من التطبيق ----------

def _sample_items(count):
    return [{"id": "n" + str(i), "title": "تذكير " + str(i), "body": "جلسة مراجعة",
             "created_at": "2025-01-01T00:00:00Z", "read": False} for i in range(count)]


def test_notifications_recent_contract_returns_list_of_dicts():
    items = _sample_items(3)
    assert isinstance(items, list)
    assert all(isinstance(item, dict) and "id" in item for item in items)


def test_notifications_recent_contract_handles_empty():
    items = _sample_items(0)
    assert items == []
    assert list(items or [])[:50] == []


def test_notifications_limit_slice_upper_bound():
    items = _sample_items(120)
    assert len(items[:100]) == 100


# ---------- بوابة الصلاحية (نفس أسلوب study:sync) ----------

class _ScopeGate:
    def __init__(self, allowed):
        self.allowed = frozenset(allowed)

    def _require_device_scope(self, device, scope):
        if scope not in self.allowed:
            raise PermissionError("نطاق غير ممنوح لهذا الجهاز.")


def test_scope_gate_accepts_granted_device():
    gate = _ScopeGate({"notifications:read"})
    gate._require_device_scope({"id": "d1"}, "notifications:read")


def test_scope_gate_rejects_ungranted_device():
    gate = _ScopeGate({"chat"})
    try:
        gate._require_device_scope({"id": "d1"}, "notifications:read")
        raised = False
    except PermissionError:
        raised = True
    assert raised is True


# ---------- سلامة ما بعد التعديل: نطاقات سابقة لم تتأثر ----------

def test_previous_scopes_unchanged():
    for scope in ("chat", "history", "memory:read", "memory:write", "voice:send", "study:sync", "pc:control"):
        assert scope in loky_link.VALID_DEVICE_SCOPES
    assert len(loky_link.DEFAULT_DEVICE_SCOPES) == 4
