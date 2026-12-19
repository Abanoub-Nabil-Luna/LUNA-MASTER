# -*- coding: utf-8 -*-
"""bootstrap التطبيق — يملك ServiceRegistry/EventBus/PermissionManager/السجل المنظم.

قواعد صارمة:
- **لا ينشئ موجّه نماذج ثانيًا**: يستقبل نسخة MODEL_ROUTER الحقيقية ويسجّلها كما هي.
- **لا يستبدل تخزين JSON**: مهايئ الذاكرة هنا "استرجاع سياق محادثة" فقط،
  وليس ذاكرة طويلة الأمد ولا تخزينًا دائمًا — موثّق بصرامة.
- التهيئة والإيقاف صريحان: initialize()/shutdown().
- يُختبر headless (بلا Qt إطلاقًا).
"""
from __future__ import annotations

from modules.foundation.contracts import IMPLEMENTED, ModuleManifest, require_valid_manifest
from modules.foundation.events import EventBus
from modules.foundation.logging_setup import StructuredLogger
from modules.foundation.permissions import PermissionManager
from modules.foundation.registry import ServiceRegistry

APP_LOGGER_NAME = 'luna.app'


class RouterAdapter:
    """مهايئ رقيق فوق موجّه النماذج الحقيقي — **لا ينشئ موجّهًا** ولا يغيّر مزوّده."""

    def __init__(self, router):
        self._router = router

    def complete(self, messages, **kwargs):
        return self._router.complete(messages, **kwargs)

    def status(self) -> dict:
        return self._router.status()

    def is_ready(self, purpose=None) -> bool:
        return self._router.is_ready(purpose)

    @property
    def provider(self) -> str:
        return self._router.provider


class ContextMemoryAdapter:
    """استرجاع سياق المحادثة فقط (build_model_context الحقيقي).

    ما يفعله: بناء سياق الرسائل السابقة لطلب النموذج.
    ما لا يفعله: تخزين دائم، ذاكرة طويلة الأمد، بحث دلالي، تعديل ملفات JSON.
    """

    def __init__(self, build_context_fn):
        self._build = build_context_fn

    def build(self, conversation: list, query: str = '', **kwargs):
        return self._build(conversation, query, **kwargs)


class AppFoundation:
    """الحد الوحيد بين التطبيق ووحدات الأساس — تهيئة وإيقاف صريحان."""

    def __init__(self):
        self.bus = EventBus()
        self.registry = ServiceRegistry()
        self.permissions = PermissionManager()
        self.logger = StructuredLogger(APP_LOGGER_NAME)
        self._initialized = False

    # --- التهيئة الصريحة ------------------------------------------------------
    def initialize(self, model_router=None, context_memory_fn=None) -> dict:
        """يسجّل الخدمات الحقيقية الموجودة — بلا إنشاء بدائل.

        model_router: نسخة ModelRouter الحالية من main.py (إلزامية عند التسجيل).
        context_memory_fn: دالة build_model_context الحقيقية من loky_dialog_memory.
        """
        if model_router is not None:
            require_valid_manifest(MODEL_ROUTER_MANIFEST)
            self.registry.register(
                MODEL_ROUTER_MANIFEST,
                factory=lambda: RouterAdapter(model_router))
        if context_memory_fn is not None:
            require_valid_manifest(DIALOG_MEMORY_MANIFEST)
            self.registry.register(
                DIALOG_MEMORY_MANIFEST,
                factory=lambda: ContextMemoryAdapter(context_memory_fn))
        report = self.registry.initialize_all()
        self._initialized = True
        self.logger.info('foundation initialized', modules=str(len(report)))
        return report

    def create_execution_gate(self, audit=None):
        """إنشاء بوابة التنفيذ المرتبطة بمدير الصلاحيات المملوك لهذا التطبيق.

        يجب أن تستخدم الوحدات هذه الدالة بدل إنشاء ExecutionGate مستقل؛
        بذلك تظل كل موافقات التطبيق خلف PermissionManager واحد.
        """
        from .gates import ExecutionGate

        return ExecutionGate(self.permissions, audit=audit)

    # --- الاستعلام ------------------------------------------------------------
    def service(self, module_id: str):
        return self.registry.get(module_id)

    def is_initialized(self) -> bool:
        return self._initialized

    # --- الإيقاف الصريح --------------------------------------------------------
    def shutdown(self) -> list:
        """إيقاف مرتّب — يعيد أخطاء التنظيف المراقَبة إن وُجدت."""
        self.registry.stop_all()
        self._initialized = False
        self.logger.info('foundation shutdown')
        return list(self.registry.last_stop_errors)


MODEL_ROUTER_MANIFEST = ModuleManifest(
    id='luna.model_router',
    name='LUNA Model Router (existing instance)',
    version='1.0.0',
    interface_role='ai_provider',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='lok_model_router:ModelRouter',
    description='يسجّل موجّه النماذج الحقيقي الموجود (lok_model_router) كما هو — '
                'بلا إنشاء نسخة ثانية وبلا تغيير المزوّد أو fallback.',
    known_limitations='مهايئ عرض للقراءة؛ تحكم المزوّد يبقى في main.py كما هو',
    test_evidence='tests/test_model_router.py + tests/test_integration_bootstrap.py',
)

DIALOG_MEMORY_MANIFEST = ModuleManifest(
    id='luna.dialog_memory',
    name='LUNA Conversation Context Memory (existing)',
    version='1.0.0',
    interface_role='memory_engine',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='loky_dialog_memory:build_model_context',
    description='استرجاع سياق المحادثة فقط (build_model_context الحقيقي) — '
                'ليس ذاكرة طويلة الأمد ولا تخزينًا دائمًا؛ JSON قائم لا يُلمس.',
    known_limitations='سياق طلب فقط؛ لا بحث دلالي ولا provenance بعد',
    test_evidence='tests/test_dialog_memory.py + tests/test_integration_bootstrap.py',
)
