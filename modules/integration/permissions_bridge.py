# -*- coding: utf-8 -*-
"""جسر الصلاحيات: بوابات الواجهة القديمة (permission_gates) → المدير المركزي.

نظام قرار واحد صادق:
- الواجهة القديمة تبقى مكان طلب إذن المستخدم الفعلي (لا واجهة صلاحيات ثانية).
- كل منح/منع من المستخدم المباشر **يُسجَّل مركزيًا** في PermissionManager
  (scope='session' قابلة للإبطال) حتى لا تظهر صلاحية مُفعَّلة في الواجهة
  بينما المدير المركزي جاهل بها.
- الخريطة موثقة ومختبرة — لا قبول عمياء لمعرّفات من payload غير موثوق:
  الأصل هنا دائمًا "قرار مستخدم مباشر عبر كود التطبيق الموثوق".

لا يُستورد هذا الملف من وحدات core (اتجاه الاستيراد: main → integration).
"""
from __future__ import annotations

from typing import Any, Callable

# خريطة بوابات الواجهة القديمة → مستويات الصلاحية المركزية.
# معرفات بلا مقابل مركزي (screen_view/camera_capture تُدار قديمًا لكن قرار
# الخصوصية فيها يُمنح مركزيًا عبر privacy_read).
LEGACY_GATE_TO_CENTRAL: dict[str, tuple[str, ...]] = {
    'computer_agent': ('app_control', 'shell', 'privacy_read'),
    'launch_apps': ('app_control',),
    'web_access': ('browser',),
    'workflow_automation': ('app_control',),
    'file_create': ('fs_write',),
    'file_edit': ('fs_write',),
    'mouse_keyboard': ('app_control',),
    'window_automation': ('app_control',),
    'screen_view': ('privacy_read',),
    'camera_capture': ('privacy_read',),
}


def central_permissions_for_gate(gate_id: str) -> tuple[str, ...]:
    """المستويات المركزية المقابلة لبوابة واجهة (توبل فارغ = بلا مقابل)."""
    return LEGACY_GATE_TO_CENTRAL.get(str(gate_id or '').strip(), ())


def sync_legacy_gate(permissions: Any, gate_id: str, enabled: bool,
                     description: str = '') -> list[tuple[str, str, str]]:
    """يسجّل قرار المستخدم المباشر في المدير المركزي.

    - enabled=True: منح موافقة جلسة (session) قابلة للإبطال لكل مستوى مقابل.
    - enabled=False: إبطال موافقات الجلسة لكل مستوى مقابل.
    - الأصل دائمًا "قرار مستخدم مباشر" — تُستدعى فقط من كود التطبيق الموثوق.
    - ترجع [(action, permission, detail)] للمراقبة؛ لا تُخفي أخطاء المدير المركزي.
    """
    results: list[tuple[str, str, str]] = []
    for level in central_permissions_for_gate(gate_id):
        try:
            if enabled:
                approval = permissions.approvals.grant(
                    level, description or f'UI gate: {gate_id}', scope='session')
                results.append(('granted', level, getattr(approval, 'id', '')))
            else:
                count = permissions.revoke_permission(
                    level, f'UI gate disabled: {gate_id}')
                results.append(('revoked', level, str(count)))
        except Exception as exc:  # فشل المدير المركزي لا يُكتم — يُبلَّغ عنه
            results.append(('error', level, f'{type(exc).__name__}: {exc}'))
    return results


def make_central_sync_callback(permissions_getter: Callable[[], Any],
                               audit: Callable[[str, dict], None]) -> Callable[[str, bool], None]:
    """يُبنى كالُباك يُمرَّر لواجهة البوابات القديمة (lok_partial_features).

    permissions_getter: يُرجع المدير المركزي أو None (تُسقط المزامنة وتُدقَّق).
    audit: دالة تدقيق من main (LOK.audit) — فشل المزامنة يبقى مرئيًا.
    """
    def _sync(gate_id: str, enabled: bool) -> None:
        permissions = permissions_getter()
        if permissions is None:
            audit('permission_sync_skipped', {
                'gate': str(gate_id)[:60], 'enabled': bool(enabled),
                'reason': 'central foundation unavailable'})
            return
        results = sync_legacy_gate(permissions, gate_id, enabled,
                                   description='user decision via UI gate')
        audit('permission_central_sync', {
            'gate': str(gate_id)[:60], 'enabled': bool(enabled),
            'results': str(results)[:300]})
    return _sync
