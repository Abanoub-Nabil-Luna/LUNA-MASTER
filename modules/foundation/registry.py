# -*- coding: utf-8 -*-
"""سجل الخدمات — ServiceRegistry: تسجيل/اكتشاف/تهيئة مرتّبة حسب الاعتماديات.

بدلاً من أن تعدّل كل وحدة جديدة ملفات core متعددة، تسجّل نفسها هنا عبر
ModuleManifest + مصنع (factory). التهيئة تتم بترتيب اعتمادي (topological)،
ومن يفشل يُعلَم بحالته الصحية بدلاً من إسقاط التطبيق كله.
"""
from __future__ import annotations

import copy
import threading
from typing import Callable

from .contracts import ModuleManifest, require_valid_manifest

UNKNOWN = 'unknown'
HEALTHY = 'healthy'
DEGRADED = 'degraded'
FAILED = 'failed'


class RegistryError(KeyError):
    pass


class ServiceRegistry:
    """سجل خيط-الآمن (thread-safe) للخدمات والوحدات."""

    def __init__(self, on_stop_error: Callable[[str, Exception], None] | None = None):
        self._lock = threading.RLock()
        self._manifests: dict = {}
        self._factories: dict = {}
        self._instances: dict = {}
        self._health: dict = {}
        self._errors: dict = {}
        # قفل تهيئة لكل وحدة — يمنع تهيئة مزدوجة عند تزامن الخيوط،
        # ويسمح لـfactory بأن يستدعي السجل أو يطلق خيوطًا دون احتكاز القفل العام.
        self._init_locks: dict = {}
        self._on_stop_error = on_stop_error
        self.last_stop_errors: list = []  # [(module_id, error)] — مراقِبة لا صامتة

    # --- التسجيل ----------------------------------------------------------
    def register(self, manifest: ModuleManifest, factory: Callable[[], object] | None = None) -> None:
        # Validate and retain our own snapshot. The caller must not be able to
        # mutate the live dependency graph or permission contract after registration.
        if not isinstance(manifest, ModuleManifest):
            raise RegistryError("manifest must be a ModuleManifest")
        try:
            safe_manifest = copy.deepcopy(manifest)
        except Exception as exc:
            raise RegistryError("manifest could not be copied safely") from exc
        require_valid_manifest(safe_manifest)
        with self._lock:
            if safe_manifest.id in self._manifests:
                raise RegistryError(f'duplicate module id: {safe_manifest.id}')
            self._manifests[safe_manifest.id] = safe_manifest
            self._factories[safe_manifest.id] = factory
            self._health[safe_manifest.id] = UNKNOWN
            self._errors[safe_manifest.id] = None

    def unregister(self, module_id: str) -> None:
        with self._lock:
            self._manifests.pop(module_id, None)
            self._factories.pop(module_id, None)
            self._instances.pop(module_id, None)
            self._health.pop(module_id, None)
            self._errors.pop(module_id, None)

    # --- الاستعلام ---------------------------------------------------------
    def manifest(self, module_id: str) -> ModuleManifest:
        with self._lock:
            if module_id not in self._manifests:
                raise RegistryError(module_id)
            return copy.deepcopy(self._manifests[module_id])

    def ids(self) -> list:
        with self._lock:
            return sorted(self._manifests)

    def by_role(self, interface_role: str) -> list:
        with self._lock:
            return sorted(
                m.id for m in self._manifests.values() if m.interface_role == interface_role
            )

    def health(self, module_id: str) -> str:
        with self._lock:
            return self._health.get(module_id, UNKNOWN)

    def error(self, module_id: str) -> Exception | None:
        with self._lock:
            return self._errors.get(module_id)

    def get(self, module_id: str):
        """الخدمة المُهيّأة (تُهيّأ كسولًا عند أول طلب) — تهيئة واحدة مضمونة.
        القفل العام يُحمل فقط لفحص الحالة؛ استدعاء factory يحدث خارجه
        حتى لا يحتكز السجل إن بدأ factory خيوطًا أو استدعى خدمات أخرى."""
        with self._lock:
            if module_id in self._instances:
                return self._instances[module_id]
            if module_id not in self._manifests:
                raise RegistryError(module_id)
            init_lock = self._init_locks.setdefault(module_id, threading.Lock())
        with init_lock:
            with self._lock:
                if module_id in self._instances:
                    return self._instances[module_id]
            return self._initialize_one(module_id)

    # --- التهيئة -----------------------------------------------------------
    def _resolve_order(self) -> list:
        """ترتيب تهيئة بطوبولوجي — يرفع عند اعتمادية دائرية أو مفقودة."""
        order, seen, stack = [], set(), set()

        def visit(mid: str) -> None:
            if mid in seen:
                return
            if mid in stack:
                raise RegistryError(f'cyclic dependency at: {mid}')
            if mid not in self._manifests:
                raise RegistryError(f'missing dependency: {mid}')
            stack.add(mid)
            for dep in self._manifests[mid].dependencies:
                visit(dep)
            stack.discard(mid)
            seen.add(mid)
            order.append(mid)

        for mid in sorted(self._manifests):
            visit(mid)
        return order

    def _initialize_one(self, module_id: str):
        """يجب استدعاؤها والقفل العام غير محتجز (خارج get القفل الأول).
        يستدعي factory خارج القفل العام تمامًا."""
        with self._lock:
            if module_id in self._instances:
                return self._instances[module_id]
            manifest = self._manifests[module_id]
            factory = self._factories.get(module_id)
            if factory is None:
                # وحدة بعقد فقط — تظل غير مُهيّأة وهذا قانوني وموثّق.
                self._health[module_id] = DEGRADED
                self._errors[module_id] = RuntimeError('no factory registered (contract-only module)')
                raise RegistryError(f'{module_id}: no factory registered')
            deps = list(manifest.dependencies)
        # تهيئة الاعتماديات أولًا — عبر get العام (أقفالها الخاصة)
        for dep in deps:
            self.get(dep)
        try:
            instance = factory()  # خارج أي قفل — آمن للخيوط والدوال العائدة
        except Exception as exc:  # فشل معزول: وحدة واحدة لا تسقط التطبيق
            with self._lock:
                self._health[module_id] = FAILED
                self._errors[module_id] = exc
            raise
        with self._lock:
            if module_id in self._instances:
                # سبق فوز خيط آخر — إرجاع المُهيّأ الحالي (لا تهيئة مزدوجة تُنشر).
                return self._instances[module_id]
            self._instances[module_id] = instance
            self._health[module_id] = HEALTHY
            self._errors[module_id] = None
            return instance

    def initialize_all(self) -> dict:
        """يُهيّئ كل الخدمات القابلة للتهيئة بترتيب اعتمادي — يرجع تقرير الحالة."""
        report = {}
        with self._lock:
            order = self._resolve_order()
        for mid in order:
            try:
                self.get(mid)
                report[mid] = self.health(mid)
            except Exception as exc:
                report[mid] = f'{self.health(mid)}: {exc}'
        return report

    def stop_all(self) -> None:
        """إيقاف رشيق: يستدعي close()/stop() إن وُجدت.
        أخطاء التنظيف ليست صامتة — تُسجَّل في last_stop_errors + on_stop_error."""
        with self._lock:
            instances = list(self._instances.items())
        self.last_stop_errors = []
        for module_id, instance in reversed(instances):  # عكس ترتيب التهيئة
            for closer in ('stop', 'close'):
                stop = getattr(instance, closer, None)
                if callable(stop):
                    try:
                        stop()
                    except Exception as exc:
                        self.last_stop_errors.append((module_id, exc))
                        if self._on_stop_error is not None:
                            try:
                                self._on_stop_error(module_id, exc)
                            except Exception:
                                pass
                    break
        with self._lock:
            self._instances.clear()
            for mid in self._health:
                self._health[mid] = UNKNOWN
