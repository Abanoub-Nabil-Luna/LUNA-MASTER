# -*- coding: utf-8 -*-
"""عقود الوحدات — ModuleManifest: من يُقدَّم إلينا، بأي حالة تحقق، وبأي مخطط إعدادات.

قاعدة صارمة: أي وحدة قادمة من فريق خارجي تُوصف بـ`implementation_status` واحدًا من
IMPLEMENTED / SAMPLE / CONTRACT_ONLY / NOT_IMPLEMENTED — ولا يجوز تقديم واجهة مجرّدة
كميزة عاملة. `validate_manifest` هو الحارس.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from typing import Any

# إصدار دلالي صارم: MAJOR.MINOR.PATCH (+ -معاينة/رقم بناء اختياريًا).
_SEMVER_RE = re.compile(
    r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)'
    r'(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$'
)


def is_valid_version(version: str) -> bool:
    """إصدار دلالي حقيقي (X.Y.Z) — '1.0' أو 'v1' أو نص حر غير مقبول."""
    return bool(_SEMVER_RE.match(version or ''))

IMPLEMENTED = 'IMPLEMENTED'      # كود حقيقي + اختبارات ناجحة موثّقة
SAMPLE = 'SAMPLE'                # مثال تعليمي — ليس جزءًا من قدرات التطبيق
CONTRACT_ONLY = 'CONTRACT_ONLY'  # العقد فقط — لا توجد مطابقة تنفيذ
NOT_IMPLEMENTED = 'NOT_IMPLEMENTED'

IMPLEMENTATION_STATUSES = (IMPLEMENTED, SAMPLE, CONTRACT_ONLY, NOT_IMPLEMENTED)

# أدوار الواجهات المعتمدة في عمارة LUNA المستهدفة (PART 4 من خطة الأساس).
INTERFACE_ROLES = (
    'ai_provider',        # مُهايئ مزوّد ذكاء اصطناعي
    'voice_engine',      # محرك صوت (STT/TTS/wake)
    'memory_engine',     # محرك ذاكرة/استرجاع
    'browser_automation',
    'computer_control',
    'research_engine',
    'task_agent',
    'workspace_connector',
    'ui_panel',          # لوحة واجهة (مكوّن عرض فقط)
    'utility',           # أداة مساعدة عامة
)

# مستويات الصلاحيات القياسية (يجب أن تتطابق مع permissions.py).
PERMISSION_LEVELS = ('none', 'fs_read', 'fs_write', 'app_control', 'browser', 'shell', 'network', 'memory_write', 'privacy_read', 'plugin_execute')


@dataclass
class ModuleManifest:
    """بيان وحدة — العقد الإلزامي لكل وحدة تُدمج في LUNA مستقبلًا."""
    id: str                          # معرّف فريد: 'luna.memory.sqlite' مثلًا
    name: str
    version: str                     # إصدار دلالي نصي
    interface_role: str              # أحد INTERFACE_ROLES
    implementation_status: str       # أحد IMPLEMENTATION_STATUSES
    dependencies: tuple = ()         # معرّفات وحدات أخرى مطلوبة وقت التشغيل
    python_dependencies: tuple = ()  # حزم pip خارجية (تدقيق الإعتماديات)
    config_schema: dict = field(default_factory=dict)  # مخطط مبسّط لـ validate في config.py
    permissions: tuple = ()          # مستويات صلاحية مطلوبة من PERMISSION_LEVELS
    events_emitted: tuple = ()       # أسماء أحداث من EVENT_SCHEMAS
    events_subscribed: tuple = ()
    entry_point: str = ''            # 'module.path:attr' للتحميل
    description: str = ''
    known_limitations: str = ''
    test_evidence: str = ''          # مسار الاختبارات + النتيجة الفعلية

    def to_dict(self) -> dict:
        d = asdict(self)
        d['dependencies'] = list(self.dependencies)
        d['python_dependencies'] = list(self.python_dependencies)
        d['permissions'] = list(self.permissions)
        d['events_emitted'] = list(self.events_emitted)
        d['events_subscribed'] = list(self.events_subscribed)
        return d


class ManifestError(ValueError):
    """بيان وحدة غير صالح — يمنع التسجيل."""


_ID_CHARS = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-')


def validate_manifest(manifest: ModuleManifest) -> list:
    """يرجع قائمة أخطاء فارغة إن كان البيان صالحًا — لا يرفع استثناء."""
    errors = []
    if not manifest.id or not set(manifest.id) <= _ID_CHARS:
        errors.append(f'invalid module id: {manifest.id!r}')
    if not manifest.name:
        errors.append('name is required')
    if not manifest.version:
        errors.append('version is required')
    elif not is_valid_version(manifest.version):
        errors.append(f'invalid semantic version (expected X.Y.Z): {manifest.version!r}')
    if manifest.interface_role not in INTERFACE_ROLES:
        errors.append(f'unknown interface_role: {manifest.interface_role!r}')
    if manifest.implementation_status not in IMPLEMENTATION_STATUSES:
        errors.append(f'unknown implementation_status: {manifest.implementation_status!r}')
    bad_deps = [d for d in manifest.dependencies
                if not d or not set(d) <= _ID_CHARS or d == manifest.id]
    if bad_deps:
        errors.append(f'invalid dependencies (must be valid ids, not self): {bad_deps}')
    bad_perms = set(manifest.permissions) - set(PERMISSION_LEVELS)
    if bad_perms:
        errors.append(f'unknown permission levels: {sorted(bad_perms)}')
    # أسماء الأحداث يجب أن تكون من المخططات المسجلة — لا أحداث خارج القاموس الموحد.
    from .events import EVENT_SCHEMAS  # استيراد مؤجل — events لا تستورد contracts
    bad_events = (set(manifest.events_emitted) | set(manifest.events_subscribed)) - set(EVENT_SCHEMAS)
    if bad_events:
        errors.append(f'unknown event names (must be in EVENT_SCHEMAS): {sorted(bad_events)}')
    if manifest.implementation_status == IMPLEMENTED and not manifest.test_evidence:
        errors.append('IMPLEMENTED modules must cite test_evidence')
    if manifest.python_dependencies and manifest.implementation_status == CONTRACT_ONLY:
        # عقد بلا تنفيذ لا ينبغي أن يطلب حزمًا وقت التشغيل
        errors.append('CONTRACT_ONLY modules must not require runtime python_dependencies')
    return errors


def require_valid_manifest(manifest: ModuleManifest) -> ModuleManifest:
    errors = validate_manifest(manifest)
    if errors:
        raise ManifestError(f'{manifest.id or "<unnamed>"}: ' + '; '.join(errors))
    return manifest


# ---------------------------------------------------------------------------
# عقد الذاكرة الموحد (المرحلة الثانية من خطة التطوير — §7.1)
#
# العقد الفعلي مطبَّق سلفًا في modules/core: SemanticMemory (الافتراضي) هو
# المصدر، وloky_memory_factory يوحّد الخلفيات (mem0/graphiti) عبر SemanticAdapter.
# هذا Protocol يوثّق العقد نفسه في العقود الأساسية ويجعله قابلًا للفحص
# (tests/test_memory_contract.py يفرض التوافق على كل مسارات البناء).
# قاعدة الأمانة: ما لا يقدّمه محرك (دمج/نسيان/إحصاء) يُعلَن بقيم محايدة
# صادقة (SemanticAdapter) — لا ادعاء بقدرة غير موجودة.
# ---------------------------------------------------------------------------
try:
    from typing import Protocol, runtime_checkable
except ImportError:  # pragma: no cover
    Protocol = object
    runtime_checkable = lambda cls: cls  # noqa: E731


@runtime_checkable
class MemoryStoreProtocol(Protocol):
    """الحد الأدنى المتعاقد عليه لأي ذاكرة دلالية في VEIO."""

    def add(self, texts, metas=None):  # noqa: ANN001, ANN202
        """تخزين نصوص؛ يرفض الأسرار قبل أي تخزين."""
        ...

    def search(self, query, k=5, user_id=''):  # noqa: ANN001, ANN202
        """استرجاع أقرب النتائج كقائمة قواميس."""
        ...

    def observe(self, text, source='', kind='semantic', **kw):  # noqa: ANN001, ANN202
        """تسجيل ملاحظة واحدة من تدفق الحوار."""
        ...

    def context_block(self, query, limit=5):  # noqa: ANN001, ANN202
        """كتلة سياق جاهزة للحقن في prompt (نص، قد تكون فارغة)."""
        ...

    def stats(self):  # noqa: ANN102, ANN202
        """تشخيص حجم/حالة المخزن."""
        ...

    def close(self):  # noqa: ANN102, ANN202
        """إغلاق آمن — يُستدعى مرتين بلا ضرر."""
        ...
