# -*- coding: utf-8 -*-
"""توليد مستندات النطاقات الـ14 من السجل الكانوني VEIO_CAPABILITY_REGISTRY.json.

الاستخدام (من جذر المستودع):
    python docs/encyclopedia/veio/tools/generate_domain_docs.py

- السجل هو مصدر الحقيقة الوحيد للبيانات.
- الفقرة السردية «نظرة عامة على النطاق» تُحفظ من المستند الحالي إن وُجد (نص بشري
  لا يُشتق من السجل) — أي إعادة توليد تحافظ عليها.
- لا يُعدّل هذا السكربت أي شيء خارج docs/encyclopedia/veio/DOMAIN_*.md.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VEIO = os.path.dirname(HERE)
REG_PATH = os.path.join(VEIO, 'VEIO_CAPABILITY_REGISTRY.json')

EV_AR = {
    'VERIFIED_PRODUCTION': 'إنتاج مثبت',
    'OFFICIAL_PREVIEW': 'معاينة رسمية',
    'RESEARCH_ONLY': 'بحث فقط',
    'COMMUNITY_REPORTED': 'مُبلغ مجتمعيًا',
    'PARTIALLY_SUPPORTED': 'دعم جزئي',
    'INSUFFICIENT_EVIDENCE': 'أدلة غير كافية',
    'NEEDS_INVESTIGATION': 'يحتاج تحقيقًا',
}
LUNA_AR = {
    'VERIFIED_IMPLEMENTED': 'منفذ مُتحقق',
    'IMPLEMENTED_NEEDS_DEVICE_TEST': 'منفذ يحتاج اختبار جهاز',
    'PARTIALLY_IMPLEMENTED': 'منفذ جزئيًا',
    'SPECIFICATION_ONLY': 'مواصفة فقط',
    'NOT_IMPLEMENTED': 'غير منفذ',
    'NOT_AUDITED': 'غير مُدقَّق',
    'LEGACY_OR_DEPRECATED': 'قديم/مهجور',
}
DEC_AR = {
    'RESEARCH_CANDIDATE': 'مرشح بحثي',
    'RECOMMENDED_FOR_OWNER_REVIEW': 'مُرشّح لمراجعة المالك',
    'OWNER_APPROVED': 'معتمد من المالك',
    'DEFERRED': 'مؤجل',
    'NOT_RECOMMENDED': 'غير موصى به',
    'REJECTED_BY_OWNER': 'مرفوض من المالك',
}

BEHAVIOR_ROWS = [
    ('المُحفِّز', 'trigger'), ('المدخلات', 'inputs'), ('المعالجة', 'processing'),
    ('المخرجات', 'outputs'), ('التفاعل المرئي', 'interaction'), ('النجاح', 'success'),
    ('الفشل', 'failure'), ('الإلغاء', 'cancellation'), ('الاستعادة', 'recovery'),
    ('أدوات التحكم', 'controls'),
]
SEC_ROWS = [
    ('تصنيف البيانات', 'classification'), ('مدخلات حساسة', 'sensitive_inputs'),
    ('الموافقات', 'approval'), ('محلي/سحابي', 'local_vs_cloud'),
    ('خطر الأسرار', 'secrets_risk'), ('خطر الحقن', 'injection_risk'),
    ('التدقيق', 'audit'), ('الوقف الطارئ', 'emergency_stop'),
    ('السحب والانتهاء', 'revocation'), ('الاحتفاظ', 'retention'),
]
SCORE_ROWS = [
    ('قيمة المستخدم', 'user_value', 'التعقيد', 'complexity'),
    ('القيمة الاستراتيجية', 'strategic_value', 'أثر التكلفة', 'cost_implication'),
    ('الجدوى الفنية', 'feasibility', 'خطر أمني', 'security_risk'),
    ('حرجية التبعية', 'dependency_criticality', 'نضج التقنية', 'tech_maturity'),
    ('ثقة البحث', 'research_confidence', None, None),
]


def md_list(items):
    return [str(x) for x in (items or [])]


def bullet_list(label, items, backtick=False):
    its = md_list(items)
    if not its:
        return '- **%s:** —' % label
    if backtick:
        body = ', '.join('`%s`' % i for i in its)
    else:
        body = ', '.join(its)
    return '- **%s:** %s' % (label, body)


def sub_items(label, items, backtick=False, inline=False):
    its = md_list(items)
    if inline:
        return bullet_list(label, its, backtick=backtick)
    if not its:
        return '- **%s:**\n  —' % label
    if backtick:
        return '- **%s:**\n%s' % (label, '\n'.join('  - `%s`' % i for i in its))
    return '- **%s:**\n%s' % (label, '\n'.join('  - %s' % i for i in its))


def harvest_overview(path):
    """يستخرج فقرة «نظرة عامة على النطاق» من المستند الحالي إن وجد."""
    if not os.path.exists(path):
        return None
    text = open(path, encoding='utf-8').read()
    m = re.search(r'## نظرة عامة على النطاق\s*\n+(.*?)\n+\s*## قدرات النطاق', text, re.S)
    if not m:
        return None
    return m.group(1).strip()


def gen_card(c):
    st, ev, li, pm = c['status'], c['evidence'], c['luna_implementation'], c['priority_maturity']
    dep, pu, be, to, sp, qe = c['dependencies'], c['purpose'], c['behavior'], c['technical_options'], c['security_privacy'], c['quality_evaluation']
    L = []
    L.append('## %s — %s' % (c['id'], c['name_ar']))
    L.append('')
    L.append('**%s**' % c['name_en'])
    L.append('')
    L.append('**الأدلة:** %s (`%s`) · **تنفيذ LUNA:** %s (`%s`) · **قرار المنتج:** %s · **الأولوية:** `%s`'
             % (EV_AR[st['evidence']], st['evidence'], LUNA_AR[st['luna']], st['luna'], DEC_AR[st['decision']], st['priority_tier']))
    L.append('')
    related = ', '.join('`%s`' % r for r in c.get('related', [])) or '—'
    L.append('- **النطاق الفرعي:** `%s` · **القدرة الأم:** `%s` · **مرتبطة:** %s'
             % (c.get('subdomain', '-'), c.get('parent') or '—', related))
    legacy = c.get('legacy_ids', [])
    if legacy:
        L.append('- **معرفات قديمة محفوظة:** %s'
                 % ', '.join('`%s` (%s)' % (l['id'], l['catalog']) for l in legacy))
    else:
        L.append('- **معرفات قديمة محفوظة:** —')
    L.append('')
    L.append('### الغرض')
    L.append('')
    L.append('- **التعريف:** %s' % pu['definition'])
    L.append('- **مشكلة المستخدم:** %s' % pu['user_problem'])
    L.append('- **لماذا تهم:** %s' % pu['why_it_matters'])
    L.append('- **الفائدة المتوقعة:** %s' % pu['benefit'])
    L.append(sub_items('سيناريوهات تمثيلية', pu['scenarios']))
    L.append(sub_items('ما لا تفعله', pu['not_do']))
    L.append('')
    L.append('### السلوك الوظيفي')
    L.append('')
    L.append('| العنصر | الوصف |')
    L.append('|---|---|')
    for label, key in BEHAVIOR_ROWS:
        L.append('| %s | %s |' % (label, be.get(key, '—')))
    L.append('')
    L.append('### التبعيات')
    L.append('')
    L.append(bullet_list('قدرات مطلوبة', dep.get('required'), backtick=True))
    L.append(bullet_list('قدرات اختيارية', dep.get('optional'), backtick=True))
    L.append(bullet_list('أنظمة أساسية', dep.get('core_systems'), backtick=True))
    L.append(bullet_list('تكاملات خارجية', dep.get('integrations'), backtick=True))
    L.append(bullet_list('نماذج/واجهات', dep.get('models')))
    L.append(bullet_list('صلاحيات مطلوبة', dep.get('permissions'), backtick=True))
    L.append(bullet_list('عتاد/نظام', dep.get('hardware')))
    L.append('')
    L.append('### التنفيذ الحالي في LUNA')
    L.append('')
    L.append(sub_items('ملفات', li.get('files'), backtick=True))
    L.append(sub_items('اختبارات', li.get('tests'), backtick=True))
    L.append('- **الاتصال بالتشغيل:** %s' % li.get('runtime_connection', '—'))
    L.append('- **قابل لإعادة الاستخدام:** %s' % li.get('reusable', '—'))
    L.append('- **جزئي:** %s' % (li.get('partial') or '—'))
    L.append('- **غائب:** %s' % (li.get('absent') or '—'))
    L.append('- **غير مختبر:** %s' % (li.get('untested') or '—'))
    L.append('')
    L.append('> لا يُعتبر التنفيذ مكتملًا لمجرد وجود ملف أو صنف — الحكم النهائي حقل `status.luna` المُسند بأدلة.')
    L.append('')
    L.append('### الخيارات التقنية (لا قرار مزود نهائي هنا)')
    L.append('')
    L.append(sub_items('سحابي', to.get('cloud')))
    L.append(sub_items('محلي', to.get('local')))
    L.append('- **هجين:** %s' % (to.get('hybrid') or '—'))
    L.append(sub_items('نماذج', to.get('models')))
    L.append(sub_items('مفتوح المصدر', to.get('open_source')))
    L.append(sub_items('ويندوز', to.get('windows')))
    L.append('- **مقايضات:** %s' % (to.get('tradeoffs') or '—'))
    L.append('')
    L.append('### الأمن والخصوصية')
    L.append('')
    L.append('| المحور | الوصف |')
    L.append('|---|---|')
    for label, key in SEC_ROWS:
        L.append('| %s | %s |' % (label, sp.get(key, '—')))
    L.append('| الصلاحيات | `%s` |' % (', '.join(md_list(sp.get('permission_scopes'))) or '—'))
    L.append('')
    L.append('### الجودة والتقييم (مسودة معيار — ليست PRD معتمدة)')
    L.append('')
    L.append('- **الجودة المتوقعة:** %s' % qe.get('expected', '—'))
    L.append(sub_items('معايير قابلة للقياس', qe.get('criteria')))
    L.append(sub_items('سيناريوهات اختبار', qe.get('test_scenarios')))
    L.append('- **موثوقية:** %s · **زمن الاستجابة:** %s · **تكلفة:** %s'
             % (qe.get('reliability') or '—', qe.get('latency') or '—', qe.get('cost') or '—'))
    L.append(sub_items('معايير قبول (مسودة)', qe.get('acceptance')))
    L.append('')
    L.append('### الأولوية والنضج')
    L.append('')
    L.append('مقياس 1–5 موثق في `VEIO_CAPABILITY_PRIORITY_MATRIX.md`.')
    L.append('')
    L.append('| المحور | الدرجة | المحور | الدرجة |')
    L.append('|---|---|---|---|')
    for l1, k1, l2, k2 in SCORE_ROWS:
        if k2 is None:
            L.append('| %s | %s | **الأولوية الموصى بها** | **%s** |' % (l1, pm[k1], st['priority_tier']))
        else:
            L.append('| %s | %s | %s | %s |' % (l1, pm[k1], l2, pm[k2]))
    L.append('')
    L.append('**التبرير:** %s' % pm.get('rationale', '—'))
    L.append('')
    L.append('### الأدلة')
    L.append('')
    L.append(bullet_list('معرفات سجل المصادر', ev.get('source_register_ids', []), backtick=True))
    doc_refs = ev.get('phase2_document_refs', [])
    if doc_refs:
        L.append('- **مراجع مستندات Phase 2:**')
        for d in doc_refs:
            L.append('  - `%s%s`' % (d['path'], (' (%s)' % d['section']) if d.get('section') else ''))
    else:
        L.append('- **مراجع مستندات Phase 2:**\n  —')
    if ev.get('urls'):
        L.append('- **روابط مباشرة:**')
        for u in ev['urls']:
            L.append('  - <%s>' % u)
    if ev.get('publication_dates'):
        L.append('- **تواريخ النشر/الإعلان:**')
        for d in ev['publication_dates']:
            L.append('  - %s' % d)
    L.append(sub_items('مراجع شيفرة', ev.get('code_refs', []), backtick=True))
    L.append(sub_items('مراجع اختبارات', ev.get('test_refs', []), backtick=True))
    tex = ev.get('test_execution', [])
    if tex:
        L.append('- **أدلة تنفيذ الاختبارات:**')
        for t in tex:
            names = (' — أسماء: ' + ', '.join('`%s`' % n for n in t['tests'])) if t.get('tests') else ''
            run = (' · التشغيل: CI run %s (%s، commit %s)' % (t['run_id'], t.get('date', '—'), (t.get('commit') or '')[:12])) if t.get('run_id') else ''
            L.append('  - `%s`%s · السلوك: %s · النتيجة: %s%s'
                     % (t['file'], names, t['behavior'], t['result'], run))
    if ev.get('evidence_note'):
        L.append('- **مبرر الأدلة:** %s' % ev['evidence_note'])
    L.append('- **تاريخ الملاحظة:** %s · **تاريخ التدقيق:** %s · **ثقة الأدلة:** %s'
             % (ev.get('observed_date', '—'), ev.get('audit_date', '—'), ev.get('confidence', '—')))
    L.append(sub_items('شكوك مفتوحة', ev.get('open_uncertainties', [])))
    return '\n'.join(L) + '\n'


def gen_domain(dom, caps, overviews):
    letter = dom['letter']
    cards = [c for c in caps if c['domain'] == letter]
    L = []
    L.append('# النطاق %s — %s (%s)' % (letter, dom['name_en'], dom['name_ar']))
    L.append('')
    L.append('> مصدر الحقيقة: `VEIO_CAPABILITY_REGISTRY.json` — هذا المستند **مُولَّد آليًا** من السجل بتاريخ 2026-12-04، فأي تعديل جوهري يتم في السجل ثم يُعاد التوليد (يضمن اتساق Markdown↔JSON).')
    L.append('')
    L.append('> التباعدات الأربعة للحالة لكل قدرة: **أ** أدلة خارجية · **ب** تنفيذ LUNA · **ج** قرار منتج VEIO · **د** أولوية. لا سجل يحمل `OWNER_APPROVED` — كل القرارات بانتظار المالك.')
    L.append('')
    L.append('')
    L.append('## نظرة عامة على النطاق')
    L.append('')
    L.append(overviews.get(letter) or '—')
    L.append('')
    L.append('')
    L.append('## قدرات النطاق (%d)' % len(cards))
    L.append('')
    L.append('| المعرف | الاسم | الأولوية | تنفيذ LUNA |')
    L.append('|---|---|---|---|')
    for c in cards:
        L.append('| `%s` | %s | %s | %s |' % (c['id'], c['name_ar'], c['status']['priority_tier'], LUNA_AR[c['status']['luna']]))
    L.append('')
    L.append('')
    L.append('---')
    L.append('')
    for c in cards:
        L.append('')
        L.append(gen_card(c).rstrip('\n'))
        L.append('')
        L.append('')
        L.append('---')
    return '\n'.join(L).rstrip('\n') + '\n'


def main():
    reg = json.load(open(REG_PATH, encoding='utf-8'))
    caps = reg['capabilities']
    overviews = {}
    for dom in reg['domains']:
        overviews[dom['letter']] = harvest_overview(os.path.join(VEIO, dom['file']))
    for dom in reg['domains']:
        out = gen_domain(dom, caps, overviews)
        path = os.path.join(VEIO, dom['file'])
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(out)
        print('wrote', dom['file'])
    print('done: %d domain documents regenerated from registry v%s'
          % (len(reg['domains']), reg['registry_meta'].get('registry_version', '?')))


if __name__ == '__main__':
    main()
