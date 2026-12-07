# -*- coding: utf-8 -*-
"""حارس بنية main.py: منع تراكم نسخ مكررة من الكود داخل الملف.

main.py بني بالتراكم (أجيال فوق بعض)، وتحليل أولي بالأسطر وجد 3 نسخ من
دوال التشغيل و3 مواضع sys.exit على مستوى الملف. التحليل بالأسطر قد يخطئ
(حدود قد تكون داخل strings)، لذا القياس هنا عبر ast.parse — الحكم النهائي.
القاعدة: القيم لا تزيد عن الخط الأساسي المثبت أدناه، والتنظيف المخطط
خفض الخط تدريجيًا بعد التحقق من التقرير على جهاز Windows الحقيقي.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import structure_report as sr  # noqa: E402

# خط الأساس 2026-12-07 — أعلى قيم مرصودة في مراجعة المشروع.
# لا يُرفع إلا بقرار صريح موثق في PR.
BASELINE_DUPLICATE_DEFS = 60
BASELINE_SYS_EXIT_MODULE_LEVEL = 3


def test_main_parses_cleanly():
    assert sr.metrics() is not None


def test_no_growth_in_duplicate_top_level_defs():
    m = sr.metrics()
    assert m['duplicate_def_count'] <= BASELINE_DUPLICATE_DEFS, (
        'تراكم جديد لتعريفات مكررة في main.py:
'
        + json.dumps(m['duplicate_def_names'], ensure_ascii=False, indent=2))


def test_no_growth_in_module_level_sys_exit():
    m = sr.metrics()
    assert m['module_level_sys_exit'] <= BASELINE_SYS_EXIT_MODULE_LEVEL, (
        'sys.exit جديد على مستوى الملف — جيل إضافي من الكود لن يُنفذ أبدًا '
        'لأن أول sys.exit يوقف العملية: '
        + json.dumps(m['module_level_sys_exit_lines']))
