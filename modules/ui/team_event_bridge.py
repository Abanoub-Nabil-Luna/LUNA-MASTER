# -*- coding: utf-8 -*-
"""جسر أحداث فريق الوكلاء من خيط الخلفية إلى خيط الواجهة (الدفعة 3).

العقد:
* TeamEventBridge(runtime) — يسجّل نفسه مستمعًا واحدًا على TeamRuntime ويعيد بث
  كل حدث عبر إشارة Qt (eventReceived). لا تُلمس أي Widget من خيط الخلفية:
  الوحدات الأخرى تربط الإشارة بدالة تعمل في خيط الواجهة (نمط taskboard_bridge).
* بلا runtime أو بلا PySide6 → fail-closed: جسر صامت بلا أثر ولا انفجار.
* بلا منطق قرارات ولا حالة فريق مكررة — اللوحة والذاكرة ملك أنظمتها الأصلية.
"""
from __future__ import annotations

try:
    from PySide6.QtCore import QObject, Signal
    _QT_AVAILABLE = True
except Exception:  # الاختبارات headless أو بيئة بلا Qt
    QObject = object  # type: ignore[assignment, misc]
    Signal = None  # type: ignore[assignment]
    _QT_AVAILABLE = False


if _QT_AVAILABLE:
    class TeamEventBridge(QObject):  # type: ignore[no-redef]
        """إعادة بث أحداث TeamRuntime عبر إشارة Qt آمنة عبر الخيوط."""

        eventReceived = Signal(dict)

        def __init__(self, runtime=None) -> None:
            super().__init__()
            self._runtime = runtime
            if runtime is not None and hasattr(runtime, 'add_listener'):
                runtime.add_listener(self._on_event)

        def _on_event(self, event: dict) -> None:
            try:
                self.eventReceived.emit(dict(event or {}))
            except Exception:
                pass  # مستمع معطوب لا يوقف الفريق
else:
    class TeamEventBridge:  # type: ignore[no-redef]
        """نسخة headless بلا Qt: تجمّع الأحداث للاختبار."""

        def __init__(self, runtime=None) -> None:
            self._runtime = runtime
            self.events: list = []
            if runtime is not None and hasattr(runtime, 'add_listener'):
                runtime.add_listener(self._on_event)

        def _on_event(self, event: dict) -> None:
            self.events.append(dict(event or {}))


__all__ = ["TeamEventBridge"]
