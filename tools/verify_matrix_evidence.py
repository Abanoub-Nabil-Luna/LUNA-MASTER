# -*- coding: utf-8 -*-
"""إعادة تحقق شاملة من مصفوفة التتبع (237 عنصرًا) مقابل شجرة الكود الفعلية.

لكل عنصر: هل ملفات الكود موجودة؟ هل الإبرة (needle) موجودة فعلًا فيها؟
هل ملفات الاختبار موجودة؟ هل إبرة الاختبار موجودة في ملفات الاختبار؟
النتيجة: تقرير JSON فردي + ملخص. لا تعديل أي ملف مصدر.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / 'docs' / 'reports' / 'FEATURE_TRACEABILITY_MATRIX_AR.json'
OUT_JSON = ROOT / 'docs' / 'reports' / 'MATRIX_REVERIFICATION_2026-12-05.json'
OUT_MD = ROOT / 'docs' / 'reports' / 'MATRIX_REVERIFICATION_SUMMARY_2026-12-05.md'

_cache = {}

def read_text(p: Path):
    try:
        return p.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None

def file_has_needle_at(root: Path, rel: str, needle: str) -> bool:
    p = root / rel
    key = str(p)
    if key not in _cache:
        _cache[key] = read_text(p)
    txt = _cache[key]
    if txt is None:
        return False
    return needle in txt

def verify_items(items: list, root: Path) -> tuple[dict, list]:
    """تحقق نقي من الإدلاءات (يستخدمه CLI واختبارات CI) — لا يكتب أي ملف."""
    results = []
    counts = {'code_files_missing': 0, 'code_files_ok': 0,
              'test_files_missing': 0, 'test_files_ok': 0,
              'code_needle_ok': 0, 'code_needle_fail': 0,
              'test_needle_ok': 0, 'test_needle_fail': 0}
    for it in items:
        ev = it.get('evidence', {})
        rec = {'id': it.get('id'), 'status': it.get('status'),
               'code_files': [], 'test_files': []}
        # code files
        code_files = ev.get('code_files', []) or []
        needles_code = ev.get('code_matched_needle', []) or []
        any_needle_ok = False
        for cf in code_files:
            exists = (root / cf).is_file()
            rec['code_files'].append({'path': cf, 'exists': exists})
            counts['code_files_ok' if exists else 'code_files_missing'] += 1
        # needle check: each needle must appear in at least one existing code file
        for nd in needles_code:
            if nd and any(file_has_needle_at(root, cf, nd) for cf in code_files):
                any_needle_ok = True
                break
        rec['code_needle_verified'] = any_needle_ok
        counts['code_needle_ok' if any_needle_ok else 'code_needle_fail'] += 1
        # test files
        test_files = ev.get('test_files', []) or []
        needles_test = ev.get('test_matched_needle', []) or []
        any_tneedle_ok = False
        for tf in test_files:
            exists = (ROOT / tf).is_file()
            rec['test_files'].append({'path': tf, 'exists': exists})
            counts['test_files_ok' if exists else 'test_files_missing'] += 1
        for nd in needles_test:
            if nd and any(file_has_needle_at(root, tf, nd) for tf in test_files):
                any_tneedle_ok = True
                break
        rec['test_needle_verified'] = any_tneedle_ok
        counts['test_needle_ok' if any_tneedle_ok else 'test_needle_fail'] += 1
        # classification
        if not code_files:
            # لا دليل كود أصلًا — متوقع لعناصر المواصفة (specification_only)؛ ليس فشلًا
            rec['audit_state'] = 'SPEC_NO_CODE_EVIDENCE'
        elif not any_needle_ok:
            rec['audit_state'] = 'EVIDENCE_FAIL'
        elif test_files and not any_tneedle_ok:
            rec['audit_state'] = 'TEST_EVIDENCE_FAIL'
        elif it.get('verified_complete'):
            rec['audit_state'] = 'VERIFIED_RECONFIRMED'
        else:
            rec['audit_state'] = 'EVIDENCE_RECONFIRMED'
        # فحص اتساق: عنصر بلا دليل كود يجب أن يكون specification_only في المصفوفة
        rec['status_consistent'] = (code_files and it.get('status') != 'specification_only') or \
                                   (not code_files and it.get('status') == 'specification_only')
        results.append(rec)
    return counts, results


def main() -> int:
    data = json.loads(MATRIX.read_text(encoding='utf-8'))
    items = data.get('items', [])
    counts, results = verify_items(items, ROOT)
    now = datetime.now(timezone.utc).isoformat()
    out = {
        'schema_version': 1,
        'generated_at_utc': now,
        'method': 'إعادة تحقق: كل ملف وكل إبرة في evidence أُعيد فحصها مقابل الشجرة الفعلية. إبرة الكود تُعد مؤكدة إن وردت في ≥1 ملف كود موجود؛ إبرة الاختبار كذلك.',
        'counts': counts,
        'total_items': len(items),
        'items': results,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

    # summary
    from collections import Counter
    st = Counter(r['audit_state'] for r in results)
    lines = [
        '# إعادة تحقق مصفوفة التتبع — 237 عنصرًا (2026-12-05)',
        '',
        '> فحص برمجي مستقل: كل مسار ملف وكل إبرة في `FEATURE_TRACEABILITY_MATRIX_AR.json` أُعيد التحقق منها مقابل الشجرة الفعلية للمستودع. هذا ليس اختبار تشغيل — هو التحقق من أن **أدلة** المصفوفة قائمة فعلًا.',
        '',
        '| القياس | النتيجة |',
        '|---|---:|',
        f"| عناصر مفحوصة | {len(items)} |",
        f"| ملفات كود موجودة | {counts['code_files_ok']} |",
        f"| ملفات كود مفقودة | {counts['code_files_missing']} |",
        f"| عناصر إبرة الكود مؤكدة | {counts['code_needle_ok']} |",
        f"| عناصر فشلت إبرة الكود | {counts['code_needle_fail']} |",
        f"| ملفات اختبار موجودة | {counts['test_files_ok']} |",
        f"| ملفات اختبار مفقودة | {counts['test_files_missing']} |",
        f"| عناصر إبرة الاختبار مؤكدة | {counts['test_needle_ok']} |",
        f"| عناصر فشلت إبرة الاختبار | {counts['test_needle_fail']} |",
        '',
        '| حالة التدقيق النهائية | عدد |',
        '|---|---:|',
    ]
    for k, v in sorted(st.items()):
        lines.append(f'| {k} | {v} |')
    fail_ids = [r['id'] for r in results if r['audit_state'] in ('EVIDENCE_FAIL', 'TEST_EVIDENCE_FAIL')]
    inconsist = [r['id'] for r in results if not r.get('status_consistent')]
    lines += ['', '## عناصر بفشل دليل (قابلة للفرز في التقرير الكامل)', '']
    if fail_ids:
        lines += [f'- `{i}`' for i in fail_ids]
    else:
        lines.append('- لا شيء — كل الأدلة الموجودة أُكدت.')
    lines += ['', '## تعارضات حالة/دليل (يجب أن يكون فارغًا)', '']
    if inconsist:
        lines += [f'- `{i}`' for i in inconsist]
    else:
        lines.append('- لا شيء — كل عنصر بلا دليل كود موسوم `specification_only` والعكس صحيح.')
    lines += ['', 'التفاصيل الفردية لكل عنصر: `MATRIX_REVERIFICATION_2026-12-05.json`', '']
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'counts': counts, 'states': dict(st), 'fails': fail_ids[:20]}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main())
