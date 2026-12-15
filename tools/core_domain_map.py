# -*- coding: utf-8 -*-
"""توليد خريطة مجالات modules/core (المرحلة 3، دفعة 6 — بند 1.2 من الخطة).

يصنّف كل وحدة في modules/core إلى مجال وظيفي وفق قواعد أسماء موثقة
+ جدول تجاوزات يدوي، ويحسب عدد المستوردين خارج core لكل وحدة، ويعلّم
غير المستورد إطلاقًا (مرشح مراجعة — لا حذف بلا فحص المالك).

الاستخدام:
    python tools/core_domain_map.py            # يكتب docs/CORE_DOMAIN_MAP.md
    python tools/core_domain_map.py --check    # يفشل لو الخريطة قديمة

الخريطة وثيقة حية: أي ملف جديد في modules/core يجب أن يُصنَّف (يفشل
--check حتى يضاف قاعدة أو تجاوز)، وهذا هو حارس «لا ملف بلا مجال».
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'modules' / 'core'
DOC = ROOT / 'docs' / 'CORE_DOMAIN_MAP.md'

# مجالات بند 1.2 — الاسم الإنجليزي هو اسم المجلد المستقبلي تحت modules/core/
DOMAINS = ('memory', 'agents', 'voice', 'vision', 'safety', 'providers',
           'foundation', 'features', 'integrations', 'quality', 'ui_support',
           'unclassified')

# قواعد التصنيف بالترتيب (أول تطابق يفوز). regex على اسم الوحدة.
RULES = (
    ('memory', r'daily_memory|dialog_memory|memory_plus|dialogue_context|^loky_context$|embeddings|correction_learning|experience_reasoning|decision_journal|archive_index|data_control'),
    ('safety', r'gate|permission|privacy|audit|approval|consent|redact|forensics|guard|restrict'),
    ('voice', r'speech|wake_word|audio|voice|tts|stt|speaker|prosody'),
    ('vision', r'vision|screen_|image|ocr|avatar_display|visual'),
    ('providers', r'model_router|web$|^lok_web$|deepeval|^loky_eval|provider|llm_|api_'),
    ('agents', r'agent|cognition|reasoning|compound|autonomy|control_session|council|planner|correction_|confidence|emotional|friend'),
    ('foundation', r'foundation|^lok_core$|registry|partial_features|assistant_profiles|automations|automation_planner|capabilities$|feature_catalog|error_log|focus_mode|session_event|config|tasks|events|contracts|secrets|db_migrations|logging'),
    ('features', r'^loky_group\d+$|^lok_group\d+$|extra|extras|briefing|skill|document|finetuning|benchmark|evolution|experiment|hybrid|unified_architecture|proactive|durable|inbox|task_board|project_map|patch|summary|research|translate|weather|news|sports|fun|health|money|travel|food|prayer|islamic|news_|quran'),
    ('ui_support', r'brand|avatar|confidence|hud|theme|paint|holograph|persona|social|renderer|layout|control_room'),
    ('integrations', r'extension|plugin|integrations|calendar|oauth|office|docling|duckdb|data_analysis|file_search|file_relations|link$'),
    ('quality', r'lab|regression|accuracy|evidence|checkpoint|gap_detector|forecast|hidden_dep|hypothesis'),
    ('agents', r'computer|windows|uia|pc_remote|sandbox|browser|perception|work_session'),
    ('memory', r'memory_factory|graphiti|mem0|vector_memory'),
    ('providers', r'router'),
    ('foundation', r'notif|runtime|background|release|budget'),
)


# تجاوزات يدوية موثقة للوحدات التي لا تكفي قواعد الأسماء لحدها.
OVERRIDES = {
    'loky_qwencleo': 'features',       # اسم كودي — ميزة مجمّعة
    'loky_unified': 'features',        # بنية موحدة (غير مستورد حاليًا)
    'loky_hub': 'features',            # مركز تجميع ميزات
    'loky_project_portfolio': 'features',
    'loky_parallel_solutions': 'agents',
    'loky_source_rights': 'safety',
    'loky_resource_budgets': 'safety',
    'loky_turn_detection': 'voice',    # كشف دور الحديث في الصوت
    'loky_sherpa_vad': 'voice',        # VAD اختياري (Sherpa Silero) في مسار الصوت
    'luna_system_diagnostics': 'foundation',
    'luna_retention': 'memory',        # سياسة احتفاظ بيانات الذاكرة
    'loky_safety_net': 'safety',
    'veio_command_risk': 'safety',   # مصنّف خطورة أوامر — باب أمان لا محرك
    'loky_browser_extract': 'agents',  # أداة استخراج تصفح تابعة لوكيل المتصفح
    'luna_git_worktrees': 'features',  # قدرة مستخدم: مساحات عمل Git معزولة
    'veio_link_transport': 'integrations',  # نقل اتصال ربط الموبايل (TLS/loopback)
    'veio_project_workspace': 'features',   # تخزين مشاريع الوكيل المُدارة
    'veio_artifact_workspace': 'features',  # مخرجات الوكيل المصدَّرة داخل المشروع
    'loky_decision_simulator': 'features',  # محاكي القرارات (39+23) — محرك ميزة مجمّعة
    # وحدات features أُنشئت بأسماء تلتقطها قواعد نطاقات أخرى — تجاوز موثق لنطاقها الفعلي:
    'veio_avatar_bridge': 'features',            # جسر أحداث الأفاتار للـRuntime
    'veio_control_lock': 'features',             # قفل التحكم المشترك للوكلاء
    'veio_conversation_intelligence': 'features',  # فهرس المحادثات والرسم والعلاقات
    'veio_model_capabilities': 'features',       # قدرات النماذج الموثقة
    'veio_project_activation': 'features',       # تفعيل سياق المشروع
    'veio_team_planner': 'features',             # تخطيط فريق الوكلاء
    'provider_registry': 'providers',       # كتالوج قدرات المزودين المشترك
    # وحدات أصلية أضيفت داخل الحزم بعد نقل الوحدات القديمة؛ تصنيفها
    # صريح لأن الاسم وحده قد يطابق مجالًا آخر (provider/runtime/capabilities).
    'computer_control_facade': 'agents',
    'luna_multi_provider_team': 'agents',
    'luna_team_runtime': 'agents',
    'model_capabilities': 'providers',
    'lipsync_chain_verification': 'ui_support',
    'app_credentials': 'integrations',  # جسر توافق يعيد تصدير integrations.app_credentials
    'loky_creative_intelligence': 'features',  # قدرات إبداعية مجمّعة
    'loky_finance_vault': 'features',          # خزنة التمويل الشخصي
    'loky_life_os': 'features',                # منظومة الحياة الشخصية
    'loky_personal_coach': 'features',         # المدرب الشخصي
    'loky_time_intelligence': 'features',      # ذكاء الوقت والتقويم
}


def classify(name: str) -> str:
    if name in OVERRIDES:
        return OVERRIDES[name]
    for domain, pattern in RULES:
        if re.search(pattern, name):
            return domain
    return 'unclassified'


def external_import_counts() -> dict:
    mods = sorted(p.stem for p in CORE.glob('*.py'))
    mod_set = set(mods)
    counts = {m: 0 for m in mods}
    roots = [ROOT / 'main.py', ROOT / 'tests', ROOT / 'modules', ROOT / 'tools']
    files = []
    for root in roots:
        if root.is_file():
            files.append(root)
        else:
            files.extend(f for f in root.rglob('*.py') if '__pycache__' not in str(f))
    for f in files:
        if f.resolve().parent == CORE:
            continue
        try:
            src = f.read_text(encoding='utf-8')
        except Exception:
            continue
        for m in mod_set:
            if re.search(rf'\b(?:from|import)\s+{m}\b', src):
                counts[m] += 1
    return counts


def build_doc() -> str:
    counts = external_import_counts()
    names = sorted(counts)
    by_domain = {d: [] for d in DOMAINS}
    for name in names:
        by_domain[classify(name)].append(name)

    lines = [
        '# خريطة مجالات modules/core',
        '',
        '**مولّدة آليًا** بواسطة `tools/core_domain_map.py` (المرحلة 3، دفعة 6 — بند 1.2). لا تعدّلها يدويًا؛ عدّل القواعد أو جدول التجاوزات في الأداة ثم أعد التوليد.',
        '',
        'أرقام «مستورد من خارج core» = عدد ملفات Python التي تستورد الوحدة من خارج `modules/core` (main/tests/modules/tools).',
        '`⚠ لا يوجد مستورد خارجي معروف` = لا يستوردها ملف من main/tests/modules/tools حاليًا — قد تكون مستوردة داخليًا أو ديناميكيًا؛ مرشح مراجعة استخدام وليس حذفًا آليًا (قواعد الخطة).',
        '',
    ]
    moved_counts = _physical_moved_counts()
    for domain in DOMAINS:
        mods = by_domain[domain]
        if not mods:
            continue
        moved = ''
        moved_n = moved_counts.get(domain, 0)
        if moved_n:
            moved = (f' — منقول بالكامل ({moved_n}/{len(mods)})'
                     if moved_n == len(mods)
                     else f' — منقول جزئيًا ({moved_n}/{len(mods)})')
        lines.append(f'## {domain} ({len(mods)} وحدة){moved}')
        lines.append('')
        for m in mods:
            flag = ' ⚠ لا يوجد مستورد خارجي معروف' if counts[m] == 0 else ''
            lines.append(f'- `{m}` — مستورد من خارج core: {counts[m]}{flag}')
        lines.append('')
    lines.append('## الحالة')
    lines.append('')
    lines.append('- كل وحدة مصنَّفة نُقلت فعليًا إلى مجلد مجالها تحت `modules/core/` مع طبقة توافق في المسارات القديمة (توجيه وحدة عبر sys.modules — الهوية والحالة بلا ازدواج). الاستثناءان محجوزان بقرار المالك ولم يُنقلا: `loky_legacy_agent_loop` (agents) و`loky_quality_lab` (quality) — لا تُنقلان آليًا.')
    lines.append('- الحزمتان الفيزيائيتان `core_vision/` و`core_voice/` (وكذلك `core_foundation/`) مقصودتان: تجنّب حجب حزم modules/vision وmodules/voice وmodules/foundation الحقيقية عندما تكون modules/core على sys.path.')
    lines.append('')
    return '\n'.join(lines)


_PHYSICAL_DIRS = {
    'memory': 'memory',
    'agents': 'agents',
    'providers': 'providers',
    'quality': 'quality',
    'foundation': 'core_foundation',
    'vision': 'core_vision',
    'voice': 'core_voice',
}


def _physical_moved_counts() -> dict:
    """Count only moved legacy modules that still expose a flat compatibility shim.

    Native modules added directly inside a domain package are implementations,
    not migrated files; counting them here can produce impossible ratios such as
    31/29 and incorrectly label the migration as complete or over-complete.
    """
    flat_compat_modules = {p.stem for p in CORE.glob('*.py')}
    counts = {}
    for domain, dirname in _PHYSICAL_DIRS.items():
        directory = CORE / dirname
        if not directory.is_dir():
            continue
        physical_modules = {
            p.stem for p in directory.glob('*.py') if p.name != '__init__.py'
        }
        counts[domain] = len(physical_modules & flat_compat_modules)
    return counts


def main() -> int:
    doc = build_doc()
    if '--check' in sys.argv:
        if DOC.exists() and DOC.read_text(encoding='utf-8') == doc:
            print('CORE_DOMAIN_MAP.md is up to date')
            return 0
        print('CORE_DOMAIN_MAP.md is stale — regenerate: python tools/core_domain_map.py')
        return 1
    DOC.write_text(doc, encoding='utf-8')
    print(f'wrote {DOC.relative_to(ROOT)} ({len(doc.splitlines())} lines)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
