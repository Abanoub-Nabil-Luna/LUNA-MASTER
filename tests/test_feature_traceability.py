# -*- coding: utf-8 -*-
"""فرض إدلاءات مصفوفة تتبع الميزات في CI (المرحلة الثانية من خطة التطوير).

المصدر المنطقي الواحد: tools/verify_matrix_evidence.py (نفس منطق CLI).
هذا الاختبار يجعل انحراف المصفوفة عن الشجرة الفعلية يفشل CI بدل أن
يُكتشف في تدقيق يدوي متأخر:
- كل ملف كود/اختبار مُشار إليه موجود فعلًا.
- كل إبرة كود تُطابق ≥1 ملف كود موجود.
- كل إبرة اختبار (لعنصر يعلن ملفات اختبار) تُطابق ≥1 ملف اختبار موجود.
- لا تعارض: عنصر بلا دليل كود يجب أن يكون specification_only والعكس صحيح.

الميزات بلا ملفات اختبار معلنة (needs_setup/specification_only...) مقبولة —
الفرض على ما *علنته* المصفوفة من أدلة فقط.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MATRIX = BASE / 'docs' / 'reports' / 'FEATURE_TRACEABILITY_MATRIX_AR.json'
VERIFIER = BASE / 'tools' / 'verify_matrix_evidence.py'


def _load_verifier():
    spec = importlib.util.spec_from_file_location('verify_matrix_evidence', VERIFIER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_feature_matrix_evidence_matches_code_tree():
    verifier = _load_verifier()
    data = json.loads(MATRIX.read_text(encoding='utf-8'))
    items = data.get('items', [])
    counts, results = verifier.verify_items(items, BASE)

    missing_code = [r['id'] for r in results
                    if any(not f['exists'] for f in r['code_files'])]
    missing_tests = [r['id'] for r in results
                     if any(not f['exists'] for f in r['test_files'])]
    evidence_fail = [r['id'] for r in results
                     if r['audit_state'] == 'EVIDENCE_FAIL']
    test_evidence_fail = [r['id'] for r in results
                          if r['audit_state'] == 'TEST_EVIDENCE_FAIL']
    inconsistent = [r['id'] for r in results
                    if not r.get('status_consistent')]

    assert not missing_code, (
        f'ملفات كود مُشار إليها في المصفوفة غير موجودة: {missing_code}')
    assert not missing_tests, (
        f'ملفات اختبار مُشار إليها في المصفوفة غير موجودة: {missing_tests}')
    assert not evidence_fail, (
        f'عناصر فشلت إبرة الكود مقابل الشجرة: {evidence_fail}')
    assert not test_evidence_fail, (
        f'عناصر فشلت إبرة الاختبار مقابل الشجرة: {test_evidence_fail}')
    assert not inconsistent, (
        f'تعارض حالة/دليل (بلا كود وليست specification_only أو العكس): '
        f'{inconsistent}')
