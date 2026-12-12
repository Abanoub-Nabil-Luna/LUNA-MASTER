"""Catalog feature: LOKY-093 (العقل المعرفي الموحد).

LOKY unified architecture: 238 tracked items inside the 11 core systems.

The project tracks two inventories:
  * 160 approved catalogue features  (LOKY_ARCHITECTURE_MANIFEST_AR.json)
  * 78 capabilities/skills           (lok_capabilities.FEATURES)
The original 226 baseline requirements remain traceable; twelve capability-level
extensions are tracked on top of that baseline. This module places every item
inside the same 11 core systems instead of introducing additional main systems;
each item has one *owner* system and
the other systems it *participates* in.

Pure Python, read-only: it never changes the manifest or the capability
registry, so nothing existing is removed or rewritten.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SYSTEM_IDS = (
    'cognitive_core', 'unified_memory', 'agent_orchestrator', 'action_tool_layer',
    'multimodal_perception', 'knowledge_truth', 'security_governance',
    'reliability_recovery', 'runtime_resource', 'experience_layer',
    'extensibility_platform',
)

# Capability key -> systems. The first one owns the capability; the rest participate.
CAPABILITY_SYSTEMS: dict[str, tuple[str, ...]] = {
    'adaptive_personas': ('experience_layer', 'cognitive_core'),
    'multi_perspective_reasoning': ('cognitive_core', 'knowledge_truth'),
    'mission_briefings': ('experience_layer', 'agent_orchestrator'),
    'explainable_actions': ('security_governance', 'cognitive_core'),
    'proactive_context': ('cognitive_core', 'unified_memory', 'multimodal_perception'),
    'visual_avatar': ('experience_layer', 'multimodal_perception'),
    'spatial_hologram': ('multimodal_perception', 'experience_layer'),
    'voice_interruption': ('multimodal_perception', 'experience_layer'),
    'decision_simulation': ('cognitive_core', 'knowledge_truth'),
    'device_health_briefing': ('runtime_resource', 'experience_layer'),
    'personal_learning_paths': ('unified_memory', 'experience_layer', 'agent_orchestrator'),
    'privacy_modes': ('security_governance', 'experience_layer'),
    'long_term_memory': ('unified_memory',),
    'short_term_memory': ('unified_memory', 'cognitive_core'),
    'user_preferences': ('unified_memory', 'experience_layer'),
    'conversation_learning': ('unified_memory', 'knowledge_truth'),
    'context_awareness': ('cognitive_core', 'multimodal_perception'),
    'multi_step_planning': ('agent_orchestrator', 'cognitive_core'),
    'answer_review': ('knowledge_truth', 'reliability_recovery'),
    'voice_input': ('multimodal_perception',),
    'voice_output': ('multimodal_perception', 'experience_layer'),
    'wake_word_listener': ('multimodal_perception', 'security_governance'),
    'continuous_voice': ('multimodal_perception', 'experience_layer'),
    'voice_personas': ('experience_layer', 'multimodal_perception'),
    'speaker_recognition': ('multimodal_perception', 'security_governance'),
    'background_voice': ('multimodal_perception', 'runtime_resource'),
    'computer_control': ('action_tool_layer', 'security_governance'),
    'mouse_keyboard': ('action_tool_layer', 'security_governance'),
    'screen_understanding': ('multimodal_perception', 'action_tool_layer'),
    'window_management': ('action_tool_layer',),
    'workflow_automation': ('agent_orchestrator', 'action_tool_layer'),
    'system_monitor': ('runtime_resource',),
    'file_reading': ('multimodal_perception', 'knowledge_truth'),
    'ocr': ('multimodal_perception',),
    'project_analysis': ('knowledge_truth', 'reliability_recovery'),
    'local_file_search': ('knowledge_truth', 'action_tool_layer'),
    'file_creation': ('action_tool_layer', 'security_governance'),
    'format_conversion': ('action_tool_layer',),
    'image_video_analysis': ('multimodal_perception',),
    'reminders': ('agent_orchestrator', 'experience_layer'),
    'task_planning': ('agent_orchestrator',),
    'proactive_suggestions': ('cognitive_core', 'experience_layer'),
    'background_jobs': ('agent_orchestrator', 'runtime_resource'),
    'download_monitor': ('runtime_resource', 'security_governance'),
    'audit_log': ('security_governance',),
    'emergency_stop': ('security_governance',),
    'permission_gates': ('security_governance',),
    'suspicious_process_detection': ('security_governance', 'runtime_resource'),
    'file_safety_scan': ('security_governance',),
    'vscode_integration': ('action_tool_layer', 'extensibility_platform'),
    'code_diagnostics': ('reliability_recovery', 'action_tool_layer'),
    'self_improvement': ('reliability_recovery', 'extensibility_platform', 'cognitive_core'),
    'sandbox_tests': ('reliability_recovery',),
    'plugin_system': ('extensibility_platform',),
    'web_learning': ('knowledge_truth', 'unified_memory'),
    'source_verification': ('knowledge_truth',),
    'local_knowledge_base': ('knowledge_truth', 'unified_memory'),
    'offline_tasks': ('runtime_resource', 'agent_orchestrator'),
    'media_control': ('action_tool_layer', 'experience_layer'),
    'utilities': ('action_tool_layer', 'experience_layer'),
    'translation_writing': ('cognitive_core', 'experience_layer'),
    'meeting_notes': ('multimodal_perception', 'unified_memory', 'security_governance'),
    'camera_recognition': ('multimodal_perception',),
    'usage_analytics': ('runtime_resource', 'unified_memory'),
    'backup_restore': ('reliability_recovery',),
    'study_workspace': ('experience_layer', 'unified_memory', 'knowledge_truth', 'agent_orchestrator'),
    'answer_quality_lab': ('reliability_recovery', 'knowledge_truth', 'cognitive_core'),
    'model_evaluation_lab': ('reliability_recovery', 'runtime_resource', 'cognitive_core'),
    'model_finetuning': ('extensibility_platform', 'runtime_resource', 'reliability_recovery'),
    'hybrid_runtime': ('runtime_resource', 'agent_orchestrator', 'security_governance'),
    'audio_denoising': ('multimodal_perception', 'runtime_resource'),
    'lecture_transcription': ('multimodal_perception', 'knowledge_truth', 'unified_memory'),
    'video_lecture_summary': ('experience_layer', 'cognitive_core', 'multimodal_perception', 'knowledge_truth'),
    'source_based_exams': ('experience_layer', 'knowledge_truth', 'agent_orchestrator'),
    'quiz_auto_grading': ('reliability_recovery', 'experience_layer', 'knowledge_truth'),
    'pdf_authoring_images': ('action_tool_layer', 'experience_layer', 'multimodal_perception'),
    'image_generation': ('multimodal_perception', 'action_tool_layer', 'extensibility_platform'),
}

# The manifest lists the systems a catalogue feature *participates* in, shared by a
# whole group. To pick the owner we look for hints in the feature name among those
# participating systems; with no hint, the manifest's first system owns it.
OWNER_HINTS: dict[str, tuple[str, ...]] = {
    'unified_memory': ('ذاكر', 'تذكر', 'ذكريات', 'سياق', 'خريطة المعرفة', 'ملف شخصي', 'تصحيحات', 'memory'),
    'agent_orchestrator': ('مهام', 'المهام', 'وكيل', 'وكلاء', 'مساعدين', 'سير عمل', 'جدول', 'أتمت', 'تنفيذ',
                           'وقت', 'متوازي', 'مشاريع', 'المشاريع', 'استقلال', 'task', 'autonomous', 'agent'),
    'action_tool_layer': ('تحكم', 'أدوات', 'ملفات', 'نافذ', 'النوافذ', 'ماوس', 'كيبورد', 'أوامر', 'تصميم',
                          'ألعاب', 'إلكترونيات', 'تنظيم', 'برامج', 'البرمجيات', 'browser', 'engineer'),
    'multimodal_perception': ('صوت', 'صور', 'صورة', 'كاميرا', 'فيديو', 'شاشة', 'نبرة', 'حديث', 'بصري',
                              'متحدث', 'كلام', 'نطق', 'حواس', 'إيماءات', 'multimodal', 'image'),
    'knowledge_truth': ('بحث', 'الباحث', 'مصدر', 'مصادر', 'تحقق', 'معرفة', 'أدلة', 'ثقة', 'دلالي', 'knowledge',
                        'حقيقة', 'اكتشاف'),
    'security_governance': ('أمن', 'أمان', 'حماية', 'صلاحي', 'خصوصية', 'طوارئ', 'تدقيق', 'مخاطر', 'الحارس',
                            'تهديد', 'تحقيق', 'سلسلة التوريد', 'الموافقات'),
    'reliability_recovery': ('اختبار', 'استعادة', 'تراجع', 'نسخ', 'تعاف', 'جودة', 'تقييم', 'فحص', 'إصلاح',
                             'مراجع', 'كوارث', 'استمرارية العمل', 'تجارب', 'معزول', 'إصدارات', 'فرضيات',
                             'assessment'),
    'runtime_resource': ('موارد', 'أداء', 'مراقبة', 'بطارية', 'حرارية', 'استهلاك'),
    'experience_layer': ('واجهة', 'الواجهة', 'شخصية', 'أسلوب', 'تفاعل', 'ثيم', 'عرض', 'تلخيص', 'المدرس',
                         'تدريس', 'حوار', 'ترجم', 'المترجم', 'podcast', 'collaborative', 'وصول'),
    'extensibility_platform': ('إضافات', 'إضافة', 'مهارات', 'مصنع', 'مكتبة', 'توسع', 'التوسع', 'mcp', 'ecosystem'),
    'cognitive_core': ('تفكير', 'قرار', 'قرارات', 'محاكاة', 'استنتاج', 'تخطيط', 'تحليل', 'استباقي', 'خبراء',
                       'العقول', 'وعي', 'social', 'سيناريو', 'السيناريوهات'),
}


# Manual corrections: {'LOKY-123': 'security_governance'}. Empty by default.
OWNER_OVERRIDES: dict[str, str] = {}

STATE_LABELS = {
    'ready': 'جاهز', 'partial': 'جزئي', 'needs_setup': 'يحتاج إعدادًا',
    'requires_feature_level_audit': 'قيد التدقيق',
    'implemented_needs_device_test': 'منفذة — يلزم اختبار الجهاز',
    'specification_only': 'مواصفة بلا تنفيذ',
}


def pick_owner(name: str, systems: list[str] | tuple[str, ...]) -> str:
    """Owner by keyword hits across all 11 systems.

    The manifest shares one system list per group, and some of those lists do not
    include the system a feature obviously belongs to (e.g. speaker recognition
    sits in a group without perception). So hints are scored over every system;
    a tie or no hit falls back to the manifest's first listed system.
    """
    text = str(name).casefold()
    scores = {sid: sum(1 for hint in hints if hint.casefold() in text) for sid, hints in OWNER_HINTS.items()}
    top = max(scores.values(), default=0)
    if top == 0:
        return systems[0]
    leaders = [sid for sid, score in scores.items() if score == top]
    for sid in systems:  # prefer a leader the manifest already lists
        if sid in leaders:
            return sid
    return leaders[0]


class UnifiedArchitecture:
    """Baseline requirements and capability extensions placed inside 11 core systems."""

    def __init__(self, manifest: dict[str, Any], capability_features: dict[str, dict[str, Any]],
                 capability_map: dict[str, tuple[str, ...]] | None = None,
                 owner_overrides: dict[str, str] | None = None):
        self.manifest = manifest or {}
        self.owner_overrides = dict(owner_overrides or OWNER_OVERRIDES)
        self.capability_map = dict(capability_map or CAPABILITY_SYSTEMS)
        self.systems: dict[str, dict[str, Any]] = {
            c['id']: c for c in self.manifest.get('core_systems', []) if c.get('id')
        }
        self.items: list[dict[str, Any]] = []
        for f in self.manifest.get('features', []):
            systems = list(f.get('core_systems') or [])
            owner = (self.owner_overrides.get(f.get('id')) or pick_owner(f.get('name', ''), systems)) if systems else None
            added = bool(owner and owner not in systems)
            if added:  # the owner always participates in its own item
                systems.insert(0, owner)
            self.items.append({
                'id': f.get('id'), 'source': 'catalog', 'name': f.get('name', ''),
                'group': f.get('group', ''), 'systems': systems, 'owner': owner,
                'owner_added_by_merge': added,
                'state': f.get('implementation_state', 'requires_feature_level_audit'),
            })
        for key, info in capability_features.items():
            systems = list(self.capability_map.get(key, ()))
            self.items.append({
                'id': 'CAP-' + key, 'source': 'capability', 'name': info.get('label', key),
                'group': info.get('group', ''), 'systems': systems,
                'owner': systems[0] if systems else None, 'state': info.get('state', 'ready'),
            })

    @classmethod
    def from_project(cls, project_dir: str | Path, capability_features: dict[str, dict[str, Any]]):
        project_root = Path(project_dir)
        path = project_root / 'data' / 'catalogs' / 'LOKY_ARCHITECTURE_MANIFEST_AR.json'
        legacy_path = project_root / 'LOKY_ARCHITECTURE_MANIFEST_AR.json'
        if not path.is_file() and legacy_path.is_file():
            path = legacy_path
        try:
            manifest = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            manifest = {}
        return cls(manifest, capability_features)

    # ---- queries -------------------------------------------------
    def system_name(self, system_id: str) -> str:
        return self.systems.get(system_id, {}).get('name', system_id)

    def by_owner(self) -> dict[str, list[dict[str, Any]]]:
        tree: dict[str, list[dict[str, Any]]] = {sid: [] for sid in self.systems or SYSTEM_IDS}
        for item in self.items:
            tree.setdefault(item['owner'], []).append(item)
        return tree

    def participants(self, system_id: str) -> list[dict[str, Any]]:
        return [i for i in self.items if system_id in i['systems']]

    def resolve_system(self, text: str) -> str | None:
        """Accept an id (`unified_memory`), an Arabic name or part of it."""
        value = str(text or '').strip().casefold()
        if not value:
            return None
        for sid, info in self.systems.items():
            if value == sid.casefold() or value == info.get('name', '').casefold():
                return sid
        for sid, info in self.systems.items():
            if value in info.get('name', '').casefold():
                return sid
        return None

    def counts(self) -> dict[str, int]:
        return {
            'total': len(self.items),
            'catalog': sum(1 for i in self.items if i['source'] == 'catalog'),
            'capabilities': sum(1 for i in self.items if i['source'] == 'capability'),
            'systems': len(self.systems),
        }

    # ---- integrity ------------------------------------------------
    def validate(self) -> list[str]:
        """Return a list of problems; an empty list means the merge is consistent."""
        problems: list[str] = []
        if tuple(sorted(self.systems)) != tuple(sorted(SYSTEM_IDS)):
            problems.append('الأنظمة الأساسية في الـ manifest لا تطابق الأنظمة الـ11 المعتمدة.')
        counts = self.counts()
        if counts['catalog'] != 160:
            problems.append(f"عدد ميزات الكتالوج {counts['catalog']} بدل 160.")
        ids = [i['id'] for i in self.items]
        if len(ids) != len(set(ids)):
            problems.append('يوجد معرّف مكرر بين العناصر.')
        for item in self.items:
            if not item['systems']:
                problems.append(f"{item['id']}: غير مربوط بأي نظام.")
            elif item['owner'] not in item['systems']:
                problems.append(f"{item['id']}: المالك ليس ضمن أنظمته.")
            unknown = [s for s in item['systems'] if s not in self.systems]
            if unknown:
                problems.append(f"{item['id']}: نظام غير معروف {unknown}.")
        stale = sorted(set(self.capability_map) - {i['id'][4:] for i in self.items if i['source'] == 'capability'})
        if stale:
            problems.append(f"مهارات في خريطة الدمج غير موجودة في السجل: {stale}.")
        for sid, owned in self.by_owner().items():
            if not owned:
                problems.append(f"النظام {sid} لا يملك أي عنصر.")
        return problems

    # ---- reports --------------------------------------------------
    def _state_summary(self, items: list[dict[str, Any]]) -> str:
        counts: dict[str, int] = {}
        for item in items:
            counts[item['state']] = counts.get(item['state'], 0) + 1
        order = ('ready', 'partial', 'needs_setup', 'implemented_needs_device_test',
                 'specification_only', 'requires_feature_level_audit')
        return '، '.join(f"{STATE_LABELS.get(s, s)}: {counts[s]}" for s in order if s in counts)

    def report(self, system: str | None = None) -> str:
        c = self.counts()
        if system:
            sid = self.resolve_system(system)
            if sid is None:
                return 'لم أجد نظامًا بهذا الاسم. اكتب «اعرض الأنظمة المعمارية» لرؤية الأسماء.'
            owned = self.by_owner().get(sid, [])
            shared = [i for i in self.participants(sid) if i['owner'] != sid]
            lines = [f"{self.system_name(sid)} ({sid})", self.systems.get(sid, {}).get('role', ''),
                     f"يملك {len(owned)} عنصرًا ويشارك في {len(shared)} آخر — {self._state_summary(owned)}", '']
            for label, source in (('ميزات الكتالوج', 'catalog'), ('المهارات', 'capability')):
                rows = [i for i in owned if i['source'] == source]
                if rows:
                    lines.append(f"{label} ({len(rows)}):")
                    lines += [f"• {i['name']} — {STATE_LABELS.get(i['state'], i['state'])}" for i in rows]
                    lines.append('')
            return '\n'.join(lines).rstrip()
        lines = [f"معمارية LOKY الموحدة — {c['total']} عنصرًا داخل {c['systems']} نظامًا",
                 f"({c['catalog']} ميزة من الكتالوج + {c['capabilities']} مهارة؛ كل عنصر يتبع نظامًا مالكًا ويشارك في أنظمة أخرى)", '']
        for n, (sid, owned) in enumerate(self.by_owner().items(), 1):
            shared = len([i for i in self.participants(sid) if i['owner'] != sid])
            lines.append(f"{n}. {self.system_name(sid)}: {len(owned)} عنصرًا (+{shared} مشاركة) — {self._state_summary(owned)}")
        lines += ['', 'لتفاصيل نظام: «اعرض عناصر نظام <الاسم>». حالة «قيد التدقيق» تعني مواصفة معتمدة لم يُدقَّق تنفيذها بعد.']
        return '\n'.join(lines)

    def export(self) -> dict[str, Any]:
        """Machine-readable merged registry (written to LOKY_UNIFIED_226_MAP_AR.json)."""
        return {
            'counts': self.counts(),
            'systems': {sid: {'name': self.system_name(sid), 'owned': [i['id'] for i in items]}
                        for sid, items in self.by_owner().items()},
            'items': self.items,
            'note': 'owner = النظام الذي يتبعه العنصر في الشجرة؛ systems = كل الأنظمة المشاركة. '
                    'اختيار المالك لميزات الكتالوج يعتمد على كلمات الاسم ويمكن تعديله في OWNER_HINTS.',
        }
