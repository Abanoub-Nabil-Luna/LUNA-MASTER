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

import json
from contextlib import nullcontext
from copy import deepcopy
from typing import Any

from modules.foundation.config import load_validated_config, validate_config
from modules.foundation.interfaces import (ConfigurationPort, ContextMemoryPort, ModelRouterPort, SettingsPort,
                                           require_port)
from modules.foundation.contracts import IMPLEMENTED, ModuleManifest, require_valid_manifest
from modules.foundation.events import EventBus
from modules.foundation.logging_setup import StructuredLogger
from modules.foundation.permissions import PermissionManager
from modules.foundation.registry import ServiceRegistry

APP_LOGGER_NAME = 'luna.app'


class RouterAdapter:
    """مهايئ رقيق فوق موجّه النماذج الحقيقي — **لا ينشئ موجّهًا** ولا يغيّر مزوّده."""

    def __init__(self, router):
        self._router = require_port(router, ModelRouterPort, 'model_router')

    @property
    def router(self):
        """Return the original router for identity checks; never mutate it here."""
        return self._router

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
        if not callable(build_context_fn):
            raise TypeError('context memory builder must be callable')
        self._build = build_context_fn

    @property
    def builder(self):
        """Return the original context-builder function for identity validation."""
        return self._build

    def build(self, conversation: list, query: str = '', **kwargs):
        return self._build(conversation, query, **kwargs)



class SettingsAdapter:
    """A shared view over the existing settings owner; it creates no second store."""

    MAX_VALUE_BYTES = 1_048_576

    def __init__(self, owner):
        if not isinstance(getattr(owner, "state", None), dict):
            raise TypeError("settings owner must expose a dictionary state")
        if not callable(getattr(owner, "_save", None)):
            raise TypeError("settings owner must expose a callable _save")
        self._owner = owner
        require_port(self, SettingsPort, 'settings_adapter')

    def _lock(self):
        lock = getattr(self._owner, '_lock', None)
        return lock if lock is not None else nullcontext()

    @property
    def owner(self):
        """The existing settings owner, exposed read-only for identity checks."""
        return self._owner

    def get(self, key: str, default: Any = None) -> Any:
        if not isinstance(key, str) or not key:
            raise ValueError("settings key must be a non-empty string")
        with self._lock():
            return deepcopy(self._owner.state.get(key, default))

    def snapshot(self) -> dict[str, Any]:
        with self._lock():
            result = deepcopy(self._owner.state)
        if not isinstance(result, dict):
            raise TypeError("settings state must remain a dictionary")
        return result

    def set(self, key: str, value: Any) -> None:
        if not isinstance(key, str) or not key.strip() or len(key) > 128:
            raise ValueError("settings key must be a bounded non-empty string")
        try:
            encoded = json.dumps(
                value, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )
            if len(encoded.encode("utf-8")) > self.MAX_VALUE_BYTES:
                raise ValueError("settings value exceeds the size limit")
            safe_value = json.loads(encoded)
        except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError("settings value must be bounded finite JSON data") from exc

        with self._lock():
            existed = key in self._owner.state
            previous = deepcopy(self._owner.state.get(key))
            self._owner.state[key] = safe_value
            try:
                # The existing owner remains responsible for the file format and atomic save.
                self._owner._save()
            except Exception:
                if existed:
                    self._owner.state[key] = previous
                else:
                    self._owner.state.pop(key, None)
                raise




class ConfigurationAdapter:
    """Stable app-facing port over the existing schema validation functions."""

    def __init__(self):
        require_port(self, ConfigurationPort, "configuration_adapter")

    def validate(self, schema: dict, values: dict | None = None) -> tuple[dict, list[str]]:
        return validate_config(schema, values)

    def load(self, path, schema: dict) -> tuple[dict, list[str]]:
        return load_validated_config(path, schema)


class AppFoundation:
    """الحد الوحيد بين التطبيق ووحدات الأساس — تهيئة وإيقاف صريحان."""

    def __init__(self):
        self.bus = EventBus()
        self.registry = ServiceRegistry()
        self.permissions = PermissionManager()
        self.logger = StructuredLogger(APP_LOGGER_NAME)
        self._settings_adapter: SettingsAdapter | None = None
        self._configuration_adapter: ConfigurationAdapter | None = None
        self._execution_gate = None
        self._execution_gate_audit = None
        self._initialized = False

    # --- التهيئة الصريحة ------------------------------------------------------
    def initialize(self, model_router=None, context_memory_fn=None, settings_owner=None) -> dict:
        """يسجّل الخدمات الحقيقية الموجودة — بلا إنشاء بدائل.

        model_router: نسخة ModelRouter الحالية من main.py (إلزامية عند التسجيل).
        context_memory_fn: دالة build_model_context الحقيقية من loky_dialog_memory.
        """
        if self._initialized or self.registry.ids():
            raise RuntimeError('AppFoundation cannot be initialized more than once')
        # Registry entries are references to the already-created owners, never new services.
        for manifest, instance in (
            (EVENT_BUS_MANIFEST, self.bus),
            (PERMISSION_MANAGER_MANIFEST, self.permissions),
            (LOGGER_MANIFEST, self.logger),
        ):
            require_valid_manifest(manifest)
            self.registry.register(manifest, factory=lambda instance=instance: instance)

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
        self._configuration_adapter = ConfigurationAdapter()
        require_valid_manifest(CONFIGURATION_MANIFEST)
        self.registry.register(
            CONFIGURATION_MANIFEST,
            factory=lambda: self._configuration_adapter)

        if settings_owner is not None:
            self._settings_adapter = SettingsAdapter(settings_owner)
            require_valid_manifest(SETTINGS_MANIFEST)
            self.registry.register(
                SETTINGS_MANIFEST,
                factory=lambda: self._settings_adapter)

        if self._execution_gate is not None:
            require_valid_manifest(EXECUTION_GATE_MANIFEST)
            self.registry.register(
                EXECUTION_GATE_MANIFEST,
                factory=lambda: self._execution_gate)

        report = self.registry.initialize_all()
        failed = {module_id: status for module_id, status in report.items()
                  if status != 'healthy'}
        if failed:
            self.registry.stop_all()
            self._settings_adapter = None
            self._configuration_adapter = None
            self._execution_gate = None
            self._execution_gate_audit = None
            raise RuntimeError(
                'required application services failed to initialize: '
                + ', '.join(sorted(failed))
            )
        self._initialized = True
        self.logger.info('foundation initialized', modules=str(len(report)))
        return report

    def create_execution_gate(self, audit=None):
        """Return the one ExecutionGate owned by this AppFoundation instance.

        Repeated calls return the same gate so emergency-stop state and the
        central permission manager cannot diverge across two gate objects.
        """
        from .gates import ExecutionGate

        if self._execution_gate is None:
            self._execution_gate = ExecutionGate(self.permissions, audit=audit)
            self._execution_gate_audit = audit
        elif audit is not None and audit is not self._execution_gate_audit:
            raise RuntimeError("AppFoundation already owns an ExecutionGate with a different audit callback")

        if self._initialized and "veio.execution_gate" not in self.registry.ids():
            require_valid_manifest(EXECUTION_GATE_MANIFEST)
            self.registry.register(
                EXECUTION_GATE_MANIFEST,
                factory=lambda: self._execution_gate)
        if "veio.execution_gate" in self.registry.ids():
            return self.registry.get("veio.execution_gate")
        return self._execution_gate

    @property
    def settings(self) -> SettingsAdapter | None:
        return self._settings_adapter

    @property
    def configuration(self) -> ConfigurationAdapter | None:
        return self._configuration_adapter

    # --- الاستعلام ------------------------------------------------------------
    def service(self, module_id: str):
        return self.registry.get(module_id)

    def is_initialized(self) -> bool:
        return self._initialized

    # --- الإيقاف الصريح --------------------------------------------------------
    def shutdown(self) -> list:
        """Log before the registry closes its logger, then stop all owned services."""
        self.logger.info('foundation shutdown')
        self.registry.stop_all()
        self._initialized = False
        self._settings_adapter = None
        self._configuration_adapter = None
        self._execution_gate = None
        self._execution_gate_audit = None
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


SETTINGS_MANIFEST = ModuleManifest(
    id='veio.settings',
    name='VEIO User Settings (existing PartialFeatureSuite state)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.core.core_foundation.lok_partial_features:PartialFeatureSuite',
    description='واجهة موحدة فوق مالك الإعدادات الحالي partial_features.json دون ملف موازٍ.',
    known_limitations='القراءات القديمة تظل متوافقة؛ التكاملات الجديدة تستخدم SettingsAdapter.',
    test_evidence='tests/test_runtime_wiring_contract.py',
)


CONFIGURATION_MANIFEST = ModuleManifest(
    id='veio.configuration',
    name='VEIO Configuration Validation (existing foundation helpers)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.foundation.config:validate_config',
    description='واجهة واحدة للتحقق والتحميل المحدود بالمخطط عبر الدوال الأساسية الموجودة.',
    known_limitations='لا تملك ملف إعدادات ولا تكتب إعدادات المستخدم؛ مالك الإعدادات هو SettingsAdapter.',
    test_evidence='tests/test_runtime_wiring_contract.py + tests/test_foundation_security_infra.py',
)


EVENT_BUS_MANIFEST = ModuleManifest(
    id='veio.event_bus',
    name='VEIO Shared Event Bus (existing application instance)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.foundation.events:EventBus',
    description='يمثل نفس كائن AppFoundation.bus؛ لا ينشئ سجل الخدمات ناقلًا ثانيًا.',
    known_limitations='ناقل تكاملات التطبيق؛ EventBus القديم في LOKYFoundation له عقد مختلف ومفصول للتوافق.',
    test_evidence='tests/test_runtime_wiring_contract.py + tests/test_integration_bootstrap.py',
)

PERMISSION_MANAGER_MANIFEST = ModuleManifest(
    id='veio.permissions',
    name='VEIO Shared Permission Manager (existing application instance)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.foundation.permissions:PermissionManager',
    description='يمثل نفس كائن AppFoundation.permissions الذي تستخدمه بوابة التنفيذ والمضيف الخلفي.',
    known_limitations='قرار الصلاحية لا ينفذ الفعل بنفسه؛ وحدات التنفيذ تفحصه عند نقطة الأثر الجانبي.',
    test_evidence='tests/test_runtime_wiring_contract.py + tests/test_integration_bootstrap.py',
)

LOGGER_MANIFEST = ModuleManifest(
    id='veio.logger',
    name='VEIO Structured Application Logger (existing instance)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=(),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.foundation.logging_setup:StructuredLogger',
    description='يمثل نفس StructuredLogger المملوك لـAppFoundation دون إنشاء logger موازٍ.',
    known_limitations='لا يستبدل LOK audit؛ كلاهما يخدمان سجلين مختلفين حاليًا.',
    test_evidence='tests/test_runtime_wiring_contract.py + tests/test_foundation_security_infra.py',
)

EXECUTION_GATE_MANIFEST = ModuleManifest(
    id='veio.execution_gate',
    name='VEIO Central Execution Gate (single application instance)',
    version='1.0.0',
    interface_role='utility',
    implementation_status=IMPLEMENTED,
    dependencies=('veio.permissions', 'veio.event_bus'),
    python_dependencies=(),
    config_schema={},
    permissions=(),
    events_emitted=(),
    events_subscribed=(),
    entry_point='modules.integration.gates:ExecutionGate',
    description='بوابة واحدة تعتمد على PermissionManager المملوك للتطبيق؛ لا تنشأ بوابات مستقلة لكل خدمة.',
    known_limitations='Facade luna_gate يمرر إليها طلبات التحقق؛ إيقاف الطوارئ حالة واحدة مشتركة.',
    test_evidence='tests/test_runtime_wiring_contract.py + tests/test_integration_bootstrap.py',
)
