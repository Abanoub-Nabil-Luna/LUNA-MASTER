# -*- coding: utf-8 -*-
"""تحقق عقود هوية الخدمات المشتركة في تركيب VEIO وقت التشغيل.

هذه الوحدة لا تنشئ خدمات ولا تحتفظ بنسخ منها؛ دورها رفض تركيب التطبيق
إذا أصبح ناقل الأحداث أو مدير الصلاحيات أو بوابة التنفيذ في مسارات مختلفة.
"""
from __future__ import annotations

from typing import Any


class RuntimeWiringError(RuntimeError):
    """Raised when application components do not share their declared owner."""


def _require_same_instance(
    *,
    component_name: str,
    component: Any,
    attribute: str,
    expected: Any,
) -> None:
    actual = getattr(component, attribute, None)
    if actual is not expected:
        raise RuntimeWiringError(
            f"{component_name}.{attribute} must be the shared application instance"
        )


def assert_shared_runtime(
    *,
    bus: Any,
    permissions: Any,
    execution_gate: Any = None,
    event_bridge: Any = None,
    background_host: Any = None,
    task_board: Any = None,
) -> dict[str, bool]:
    """Validate object identity across one composed application runtime.

    The function intentionally checks object identity, not equality: two
    services with equal configuration are still separate authorities and must
    not be presented as one shared service.

    bus and permissions are the declared owners. In the normal desktop
    application they come from AppFoundation. In the documented degraded
    background-host mode they may come from that host itself; callers must not
    mix the two modes.
    """
    if bus is None:
        raise RuntimeWiringError("a shared EventBus instance is required")
    if permissions is None:
        raise RuntimeWiringError("a shared PermissionManager instance is required")

    checks: dict[str, bool] = {
        "event_bus_owner_present": True,
        "permission_manager_owner_present": True,
    }

    if execution_gate is not None:
        _require_same_instance(
            component_name="execution_gate",
            component=execution_gate,
            attribute="permissions",
            expected=permissions,
        )
        checks["execution_gate_uses_shared_permissions"] = True

    if event_bridge is not None:
        _require_same_instance(
            component_name="event_bridge",
            component=event_bridge,
            attribute="bus",
            expected=bus,
        )
        checks["event_bridge_uses_shared_bus"] = True

    if background_host is not None:
        _require_same_instance(
            component_name="background_host",
            component=background_host,
            attribute="bus",
            expected=bus,
        )
        _require_same_instance(
            component_name="background_host",
            component=background_host,
            attribute="permissions",
            expected=permissions,
        )
        checks["background_host_uses_shared_services"] = True

    if task_board is not None:
        _require_same_instance(
            component_name="task_board",
            component=task_board,
            attribute="bus",
            expected=bus,
        )
        checks["task_board_uses_shared_bus"] = True

    return checks


__all__ = ["RuntimeWiringError", "assert_shared_runtime"]
