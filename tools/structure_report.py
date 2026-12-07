# -*- coding: utf-8 -*-
"""تقرير بنية main.py — عبر ast.parse بدون تنفيذ أي كود من الملف.

تشغيل:  python tools/structure_report.py
الغرض:  قياس تكرار التعريفات ومواضع sys.exit على مستوى الملف. التحليل
        بالأسطر يخطئ حين تكون الحدود داخل strings أو دوال، لذا ast هو
        الحكم. الاختبار tests/test_main_structure_guard.py يعتمد نفس
        الدوال كخط أساس ضد التراكم الجديد.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / 'main.py'


def metrics(path=None):
    """يرجع قاموس قياسات بنية الملف — قراءة وتحليل فقط، لا تنفيذ."""
    source = (Path(path) if path else MAIN).read_text(encoding='utf-8')
    tree = ast.parse(source)
    names = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] = names.get(node.name, 0) + 1
    dup_names = {name: count for name, count in names.items() if count > 1}
    sys_exits = []
    last = None
    for node in tree.body:
        last = node
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            func = node.value.func
            if (isinstance(func, ast.Attribute) and func.attr == 'exit'
                    and isinstance(func.value, ast.Name) and func.value.id == 'sys'):
                sys_exits.append(getattr(node, 'lineno', 0))
    return {
        'total_lines': source.count('\n') + 1,
        'top_level_def_count': sum(names.values()),
        'duplicate_def_count': sum(count - 1 for count in names.values() if count > 1),
        'duplicate_def_names': dup_names,
        'module_level_sys_exit': len(sys_exits),
        'module_level_sys_exit_lines': sys_exits,
        'last_statement': type(last).__name__ if last is not None else None,
    }


if __name__ == '__main__':
    print(json.dumps(metrics(), ensure_ascii=False, indent=2))
