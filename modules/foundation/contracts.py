# -*- coding: utf-8 -*-
"""عقود الوحدات — ModuleManifest: من يُقدَّم إلينا، بأي حالة تحقق، وبأي مخطط إعدادات.

قاعدة صارمة: أي وحدة قادمة من فريق خارجي تُوصف بـ`implementation_status` واحدًا من
IMPLEMENTED / SAMPLE / CONTRACT_ONLY / NOT_IMPLEMENTED — ولا يجوز تقديم واجهة مجرّدة
كميزة عاملة. `validate_manifest` هو الحارس.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

from .secrets import scrub_text

# إصدار دلالي صارم: MAJOR.MINOR.PATCH (+ -معاينة/رقم بناء اختياريًا).
_SEMVER_RE = re.compile(
    r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)'
    r'(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$'
)


def is_valid_version(version: str) -> bool:
    """إصدار دلالي حقيقي (X.Y.Z) — يرفض كل الأنواع غير النصية."""
    return isinstance(version, str) and bool(_SEMVER_RE.fullmatch(version))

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
PERMISSION_LEVELS = ('none', 'fs_read', 'fs_write', 'app_control', 'browser', 'shell', 'network', 'memory_write', 'privacy_read', 'plugin_execute', 'computer_files', 'computer_input', 'computer_power', 'computer_screen')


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


def _string_sequence(value, label: str, errors: list[str], *, max_items: int = 500) -> list[str]:
    if not isinstance(value, (tuple, list)):
        errors.append(f'{label} must be a list or tuple of strings')
        return []
    if len(value) > max_items:
        errors.append(f'{label} exceeds the {max_items}-item limit')
        return []
    result = []
    for item in value:
        if not isinstance(item, str) or not item or len(item) > 200:
            errors.append(f'{label} contains an invalid item')
            continue
        result.append(item)
    if len(set(result)) != len(result):
        errors.append(f'{label} contains duplicate items')
    return result


def validate_manifest(manifest: ModuleManifest) -> list:
    """Validate every public manifest field without trusting its runtime types."""
    errors: list[str] = []
    if not isinstance(manifest, ModuleManifest):
        return ['manifest must be a ModuleManifest']

    module_id = manifest.id
    valid_id = (
        isinstance(module_id, str)
        and 1 <= len(module_id) <= 128
        and set(module_id) <= _ID_CHARS
    )
    if not valid_id:
        errors.append('invalid module id')

    if not isinstance(manifest.name, str) or not manifest.name.strip() or len(manifest.name) > 200:
        errors.append('name must be a non-empty string of at most 200 characters')

    if not is_valid_version(manifest.version):
        errors.append('invalid semantic version (expected X.Y.Z)')

    if not isinstance(manifest.interface_role, str) or manifest.interface_role not in INTERFACE_ROLES:
        errors.append('unknown interface_role')

    if (
        not isinstance(manifest.implementation_status, str)
        or manifest.implementation_status not in IMPLEMENTATION_STATUSES
    ):
        errors.append('unknown implementation_status')

    dependencies = _string_sequence(manifest.dependencies, 'dependencies', errors)
    for dependency in dependencies:
        if not set(dependency) <= _ID_CHARS:
            errors.append('dependencies contain an invalid module id')
            break
        if valid_id and dependency == module_id:
            errors.append('dependencies contain a self-reference')
            break

    python_dependencies = _string_sequence(
        manifest.python_dependencies, 'python_dependencies', errors
    )
    if not isinstance(manifest.config_schema, dict):
        errors.append('config_schema must be a dict')

    permissions = _string_sequence(manifest.permissions, 'permissions', errors)
    if any(permission not in PERMISSION_LEVELS for permission in permissions):
        errors.append('permissions contain an unknown permission level')

    emitted = _string_sequence(manifest.events_emitted, 'events_emitted', errors)
    subscribed = _string_sequence(manifest.events_subscribed, 'events_subscribed', errors)
    # Imported lazily to avoid a module cycle; validation itself remains fail-safe.
    from .events import EVENT_SCHEMAS
    if any(event not in EVENT_SCHEMAS for event in (*emitted, *subscribed)):
        errors.append('events contain unknown event names not in EVENT_SCHEMAS')

    text_fields = (
        ('entry_point', manifest.entry_point, 300),
        ('description', manifest.description, 4_000),
        ('known_limitations', manifest.known_limitations, 4_000),
        ('test_evidence', manifest.test_evidence, 1_000),
    )
    for field_name, field_value, limit in text_fields:
        if not isinstance(field_value, str) or len(field_value) > limit:
            errors.append(f'{field_name} must be a string of at most {limit} characters')

    if (
        isinstance(manifest.implementation_status, str)
        and manifest.implementation_status == IMPLEMENTED
        and (not isinstance(manifest.test_evidence, str) or not manifest.test_evidence.strip())
    ):
        errors.append('IMPLEMENTED modules must cite test_evidence')

    if (
        isinstance(manifest.implementation_status, str)
        and manifest.implementation_status == CONTRACT_ONLY
        and python_dependencies
    ):
        errors.append('CONTRACT_ONLY modules must not require runtime python_dependencies')

    return errors

def require_valid_manifest(manifest: ModuleManifest) -> ModuleManifest:
    errors = validate_manifest(manifest)
    if errors:
        raw_id = manifest.id if isinstance(manifest, ModuleManifest) else "<unnamed>"
        safe_id = (scrub_text(raw_id, max_chars=80, replacement='[redacted]')
                   if isinstance(raw_id, str) else "<unnamed>")
        raise ManifestError(f'{safe_id}: ' + '; '.join(errors))
    return manifest
