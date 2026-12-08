# -*- coding: utf-8 -*-
"""حارس بنية main.py: منع تراكم نسخ مكررة من الكود داخل الملف.

main.py بني بالتراكم (أجيال فوق بعض): 3 أجيال كاملة كان أول sys.exit(app.exec())
فيها عند السطر 8420 — أي أن كل ما بعده (الجيلان B وC: 4554 سطرًا، 136 تعريفًا
مكررًا، sys.exit ميتان) لا يُنفَّذ أبدًا. التنظيف تم في PR #100 بالحذف حتى نقطة
عبارة كاملة، والقياس هنا عبر ast.parse — الحكم النهائي.
القاعدة: القيم لا تزيد عن الخط الأساسي المثبت أدناه، ولا يُرفع إلا بقرار صريح
موثق في PR.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import structure_report as sr  # noqa: E402

# خط الأساس بعد تنظيف PR #100 (2026-12-08): الملف الحي كاملًا بلا أجيال ميتة.
# لا يُرفع إلا بقرار صريح موثق في PR.
BASELINE_DUPLICATE_DEFS = 0
BASELINE_SYS_EXIT_MODULE_LEVEL = 1


def test_main_parses_cleanly():
    assert sr.metrics() is not None


def test_no_growth_in_duplicate_top_level_defs():
    m = sr.metrics()
    assert m['duplicate_def_count'] <= BASELINE_DUPLICATE_DEFS, (
        'تراكم جديد لتعريفات مكررة في main.py:\n'
        + json.dumps(m['duplicate_def_names'], ensure_ascii=False, indent=2))


def test_no_growth_in_module_level_sys_exit():
    m = sr.metrics()
    assert m['module_level_sys_exit'] <= BASELINE_SYS_EXIT_MODULE_LEVEL, (
        'sys.exit جديد على مستوى الملف — جيل إضافي من الكود لن يُنفذ أبدًا '
        'لأن أول sys.exit يوقف العملية: '
        + json.dumps(m['module_level_sys_exit_lines']))
