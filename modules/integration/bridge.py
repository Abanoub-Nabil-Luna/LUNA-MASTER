# -*- coding: utf-8 -*-
"""جسر Qt الآمن بين EventBus والواجهة — تحديثات الواجهة عبر signals فقط.

القاعدة: وidgetات Qt تُحدَّث فقط عبر signal/slot مع queued connection تلقائي
عند اختلاف الخيوط — لا استدعاء مباشر لطرق widgets من خيوط عاملة أبدًا.

ملاحظة صرامة: `message.delta` **لا يُصدر** كـstreaming مزيف — مسار النموذج الحالي
completion واحد؛ streaming غير منفّذ وموثّق كغير منفّذ (انظر LUNA_EVENT_SCHEMA).
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class QtEventBridge(QObject):
    """يشترك في كل أحداث EventBus ويحوّلها إلى Qt signal آمن الخيط.

    الربط في التطبيق:
        bridge = QtEventBridge(foundation.bus)
        bridge.event_received.connect(ui_slot)  # queued تلقائيًا بين الخيوط
    """

    event_received = Signal(object)

    def __init__(self, bus, parent=None):
        super().__init__(parent)
        self._bus = bus
        self._unsubscribe = bus.subscribe('*', self._on_bus_event)
        self.received_count = 0  # تشخيص مراقَب

    @property
    def bus(self):
        """الناقل الذي يشترك فيه الجسر — للقراءة والتحقق من هوية الربط فقط."""
        return self._bus

    def _on_bus_event(self, event) -> None:
        self.received_count += 1
        # الإرسال عبر signal — الواجهة تُحدَّث في خيطها الرئيسي فقط.
        self.event_received.emit(event)

    def shutdown(self) -> None:
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
