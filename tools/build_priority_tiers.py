# -*- coding: utf-8 -*-
"""اقتراح طبقات الأولوية لكل عنصر من عناصر 237 (مقترح للمالك — ليس قرارًا).

القاعدة منشورة وشفافة بالكامل:
- MVP: العناصر المرتبطة (عبر legacy_ids الحقيقية في سجل VEIO) بقدرات سيناريوهات
  الاستخدام «موجود-مُختبَر» الخمسة: UC-01 (A-002,L-001,B-001)، UC-03 (B-001,B-002,M-001)،
  UC-05 (F-001,K-001,I-003)، UC-07 (I-002,K-001,K-002)، UC-10 (I-001,L-002).
- Core Foundation: بقية العناصر بحالة تنفيذ فعلية (implemented_needs_device_test / needs_setup).
- Version 1: حالة partial مع نظام مالك ضمن الأنظمة الأساسية الأربعة الأولى في سلسلة القيمة.
- Advanced: حالة partial أخرى.
- Future Expansion: specification_only ضمن مجموعات القدرات الاحترافية/المتقدمة.
- Deferred: specification_only آخر (بلا قرار حذف — حفظ المعرفات التاريخية).
- Not Recommended: لا يُطبق تلقائيًا — يحتاج قرار مالك صريح لكل عنصر.

ملاحظة صيغة موثقة: legacy_ids في سجل VEIO تخزن مفاتيح القدرات بدون بادئة،
بينما معرفات عناصر القدرات في المصفوفة بصيغة CAP-<key> — يطابق السكربت الاثنين.
"""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MVP_CAPS = {
    'VEIO-CAP-A-002', 'VEIO-CAP-L-001', 'VEIO-CAP-B-001', 'VEIO-CAP-B-002', 'VEIO-CAP-M-001',
    'VEIO-CAP-F-001', 'VEIO-CAP-K-001', 'VEIO-CAP-I-003', 'VEIO-CAP-I-002', 'VEIO-CAP-K-002',
    'VEIO-CAP-I-001', 'VEIO-CAP-L-002',
}
FIRST_VALUE_SYSTEMS = {'cognitive_core', 'unified_memory', 'security_governance', 'action_tool_layer'}
ADVANCED_GROUPS = ('العاشرة', 'التاسعة', 'السابعة', 'الثالثة عشرة')

reg = json.loads((ROOT / 'docs/encyclopedia/veio/VEIO_CAPABILITY_REGISTRY.json').read_text(encoding='utf-8'))
cards = next(v for v in reg.values() if isinstance(v, list) and v and isinstance(v[0], dict) and str(v[0].get('id', '')).startswith('VEIO'))
mvp_legacy = set()
for c in cards:
    if c['id'] in MVP_CAPS:
        for e in (c.get('legacy_ids') or []):
            lid = e.get('id') if isinstance(e, dict) else str(e)
            if lid:
                mvp_legacy.add(lid)

matrix = json.loads((ROOT / 'docs/reports/FEATURE_TRACEABILITY_MATRIX_AR.json').read_text(encoding='utf-8'))
unified = json.loads((ROOT / 'data/catalogs/LOKY_UNIFIED_226_MAP_AR.json').read_text(encoding='utf-8'))
owner_of = {it['id']: it.get('owner') for it in unified['items'] if isinstance(it, dict) and it.get('owner')}

matrix_ids = {it['id'] for it in matrix['items']}
mvp_matrix_ids = {lid if lid in matrix_ids else ('CAP-' + lid if ('CAP-' + lid) in matrix_ids else lid)
                  for lid in mvp_legacy}

def tier_of(it):
    iid, status, group = it['id'], it.get('status'), it.get('group', '')
    if iid in mvp_matrix_ids:
        return 'MVP', f'مرتبط عبر legacy_ids بقدرات سيناريوهات MVP الخمسة (حالته: {status})'
    if status in ('implemented_needs_device_test', 'needs_setup'):
        return 'Core Foundation', 'تنفيذ فعلي موثق (يحتاج اختبار جهاز/إعداد) — خارج نطاق MVP الحالي'
    if status == 'partial':
        if owner_of.get(iid) in FIRST_VALUE_SYSTEMS:
            return 'Version 1', 'تنفيذ جزئي داخل نظام أساسي في سلسلة القيمة الأولى'
        return 'Advanced', 'تنفيذ جزئي خارج نطاق القيمة الأولى'
    # specification_only
    if any(gk in group for gk in ADVANCED_GROUPS):
        return 'Future Expansion', 'مواصفة بلا تنفيذ في مجموعة قدرات متقدمة/احترافية'
    return 'Deferred', 'مواصفة بلا تنفيذ — تُؤجل ولا تُحذف (حفظ المعرفات)'

rows = []
for it in matrix['items']:
    t, reason = tier_of(it)
    rows.append({'id': it['id'], 'source': it['source'], 'name': it['name'],
                 'status': it['status'], 'tier': t, 'reason': reason,
                 'evidence_state': ('code+test' if it['evidence'].get('code_files') and it['evidence'].get('test_files')
                                    else ('code' if it['evidence'].get('code_files') else 'none'))})

now = datetime.now(timezone.utc).isoformat()
cnt = Counter(r['tier'] for r in rows)
out_json = ROOT / 'docs/reports/PRIORITY_TIERS_PROPOSED_2026-12-05.json'
out_json.write_text(json.dumps({
    'schema_version': 1, 'generated_at_utc': now,
    'disclaimer_ar': 'اقتراح آلي شفاف القاعدة (وليس قرار مالك): MVP مشتق حصريًا من الروابط الحقيقية legacy_ids لقدرات سيناريوهات الاستخدام المؤكدة الخمسة. كل بند يحتاج تأكيد المالك في PRD المرحلة الثالثة.',
    'mvp_rule': 'legacy_ids (بصيغتيها: المفتاح المجرد وبادئة CAP-) ∩ {' + ', '.join(sorted(MVP_CAPS)) + '}',
    'counts': dict(cnt),
    'items': rows,
}, ensure_ascii=False, indent=2), encoding='utf-8')

md = [
    '# طبقات الأولوية المقترحة — 237 عنصرًا (2026-12-05)',
    '',
    '> **اقتراح للمالك وليس قرارًا.** القاعدة منشورة في `tools/build_priority_tiers.py` والنتيجة قابلة لإعادة التوليد بالأمر:',
    '> `python tools/build_priority_tiers.py` (من جذر المستودع).',
    '',
    '| الطبقة | العدد | المعنى |',
    '|---|---:|---|',
    f"| MVP | {cnt.get('MVP', 0)} | مرتبطة حقيقيًا (legacy_ids) بقدرات السيناريوهات المؤكدة الخمسة (UC-01/03/05/07/10) |",
    f"| Core Foundation | {cnt.get('Core Foundation', 0)} | تنفيذ فعلي موثق خارج نطاق MVP الحالي |",
    f"| Version 1 | {cnt.get('Version 1', 0)} | تنفيذ جزئي داخل الأنظمة الأساسية الأولى |",
    f"| Advanced | {cnt.get('Advanced', 0)} | تنفيذ جزئي آخر |",
    f"| Future Expansion | {cnt.get('Future Expansion', 0)} | مواصفات المجموعات المتقدمة/الاحترافية |",
    f"| Deferred | {cnt.get('Deferred', 0)} | مواصفات مؤجلة — بلا حذف |",
    '',
    '- **Not Recommended: 0 تلقائيًا** — هذا التصنيف يحتاج قرار مالك صريحًا لكل عنصر ولا يُولَّد آليًا.',
    '- الأنظمة الأساسية الـ11 وسند الملكية لكل عنصر: `data/catalogs/LOKY_UNIFIED_226_MAP_AR.json` (237 = 160 ميزة + 77 قدرة؛ مجموع owned للأنظمة الـ11 = 237).',
    '- التفاصيل الفردية: `PRIORITY_TIERS_PROPOSED_2026-12-05.json`.',
    '- قدرات MVP الـ12: ' + ', '.join(sorted(MVP_CAPS)) + '',
    '',
]
(ROOT / 'docs/reports/PRIORITY_TIERS_PROPOSED_SUMMARY_2026-12-05.md').write_text('\n'.join(md), encoding='utf-8')
print(json.dumps({'mvp_legacy_count': len(mvp_legacy), 'mvp_matched': len([r for r in rows if r['tier'] == 'MVP']), 'counts': dict(cnt)}, ensure_ascii=False))
