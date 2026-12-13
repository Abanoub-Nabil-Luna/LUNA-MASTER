# -*- coding: utf-8 -*-
"""جسور الخيوط الآمنة — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 3).

جسور QObject التي تنقل تحديثات الخيوط الخلفية إلى خيط الواجهة فقط:
- _SourcesVisibilityFilter: إعادة حساب ظهور هامش المصادر عند تغيّر حجم النافذة.
- _IntegrationTestBridge: نتيجة اختبار الاتصال من خيط الشبكة.
- _ReminderDeliveryBridge: تسليم تذكيرات الشات على خيط الواجهة.
- _AgentJobCompletionBridge: إشعارات اكتمال المهام الخلفية بحفظ الخصوصية.

عقد ربط صارم بنمط العمال والعناصر: `bind(**services)` يقبل 12 اسمًا بالأسماء
الأصلية نفسها (فتبقى أجسام الكلاسات حرفية) ويرفض الناقص والزائد. كل الأسماء
المربوطة تُقرأ وقت تنفيذ الجسور (بعد حلقة الأحداث) لا وقت التثبيت — لذا
الربط المتأخر قبل `app.exec()` آمن ومكافئ تمامًا لنطاق main السابق.
"""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QEvent, QObject, QTimer, Signal, Slot

REQUIRED = ('CHAT_DATA', 'LOK', 'chat', 'proactive', 'window',
            'persist_chats', 'render_message_html', 'scroll_chat_to_end',
            'refresh_chat_list', 'refresh_sources_panel',
            '_deliver_reminder_to_session', 'add_chat_message', 'AGENT_JOBS')
_bound: dict = {}

# أسماء الموديل المربوطة (تُقرأ داخل أجسام الجسور وقت التنفيذ فقط)
CHAT_DATA: dict = {}
LOK = None
chat = None
proactive = None
window = None
persist_chats = None
render_message_html = None
scroll_chat_to_end = None
refresh_chat_list = None
refresh_sources_panel = None
_deliver_reminder_to_session = None
add_chat_message = None
AGENT_JOBS = None


def bind(**services) -> None:
    """يربط خدمات الجسور بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'ui bridges bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """نسخة للقراءة من ما رُبط فعليًا — للفحص والاختبارات."""
    return dict(_bound)



class _SourcesVisibilityFilter(QObject):
    """يعيد حساب ظهور هامش المصادر عند تغيّر حجم النافذة (عتبة 1280px)."""
    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            refresh_sources_panel()
        return super().eventFilter(obj, event)


class _IntegrationTestBridge(QObject):
    """ينقل نتيجة اختبار الاتصال من خيط الشبكة إلى الواجهة بأمان."""
    finished = Signal(str, bool, str)


class _ReminderDeliveryBridge(QObject):
    """Marshal reminder chat updates to the GUI thread, including agent-triggered run-now."""

    @Slot(str, str, str)
    def deliver_targeted(self, session_id, title, message):
        _deliver_reminder_to_session(session_id, title, message)

    @Slot(str, str)
    def deliver_generic(self, title, message):
        add_chat_message(title, message, '#7ee787')


class _AgentJobCompletionBridge(QObject):
    """Deliver privacy-safe job completion notices on the Qt GUI thread."""

    settled = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settled.connect(self._on_settled)

    @Slot(object)
    def _on_settled(self, event):
        if not isinstance(event, dict) or event.get("event") != "job.settled":
            return
        owner = str(event.get("owner", "") or "")
        job_id = str(event.get("job_id", "") or "")
        status = str(event.get("status", "") or "")
        kind = str(event.get("kind", "work") or "work")
        if not owner or not job_id or status not in {"completed", "failed", "killed"}:
            return
        session = next(
            (item for item in CHAT_DATA.get("sessions", [])
             if isinstance(item, dict) and str(item.get("id", "")) == owner),
            None,
        )
        if session is None:
            return
        labels = {
            "completed": "اكتملت",
            "failed": "انتهت بفشل",
            "killed": "اتوقفت",
        }
        message = f"المهمة الخلفية {job_id} ({kind}) {labels[status]}. استخدم job_output لعرض النتيجة."
        # استيقاظ الوكيل (خطة الإغلاق، مرحلة 3): عندما يطلب المنتج الاستيقاظ عند
        # الاكتمال، تُلحق النتيجة نفسها (مقيدة) بمحادثة المالك ليراها النموذج في
        # دوره التالي دون أي تنفيذ تلقائي للمهام. لا يُسلَّم شيء في إشعار عام.
        if event.get("wake") and status == "completed":
            try:
                data = AGENT_JOBS.read_output(owner, job_id)
                result_text = str(data.get("result", "")).strip()
                if result_text:
                    message += "\nالنتيجة:\n" + result_text[:1200]
            except Exception as exc:
                LOK.audit("job_wake_result_read_failed", {"error": type(exc).__name__})
        record = {"sender": "VEIO Jobs", "message": message}
        messages = session.get("messages")
        if not isinstance(messages, list):
            messages = []
            session["messages"] = messages
        messages.append(record)
        session["updated_at"] = datetime.now().isoformat()
        try:
            persist_chats()
        except Exception as exc:
            LOK.audit("background_job_notice_save_failed", {"error": type(exc).__name__})
            return

        # Only repaint the view when the owning conversation is already open.
        if str(CHAT_DATA.get("active_id", "")) == owner:
            chat.append(render_message_html("VEIO Jobs", message, len(messages) - 1))
            QTimer.singleShot(0, scroll_chat_to_end)
            refresh_chat_list()
        elif "proactive" in globals() and not window.isActiveWindow():
            try:
                proactive.send_notification("VEIO — مهمة خلفية", message)
            except Exception:
                pass
