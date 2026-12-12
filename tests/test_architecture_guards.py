# -*- coding: utf-8 -*-
"""اختبارات معمارية — قواعد البوابة المركزية وبنية modules (المرحلة الأولى).

الهدف فرض القواعد المكتوبة في وثائق المشروع آليًا:
1. كل وحدة تنفذ primitives حساسة (shell/حذف ملفات/pyautogui) يجب أن تمر عبر
   البوابة المركزية `luna_gate` — الوحدات الموجودة التي لا تمر بها مجمّدة في
   قائمة استثناء معلنة، والاختبار يفشل إذا **زادت** القائمة (لا تجاوز جديد)
   أو إذا شفى ملف مدرج (يجب تنظيف القائمة آنذاك لا تكراره).
2. حزمة `modules/foundation` (عقود النظام) خالية من الاستيراد الدائري.

هذه الحمايات لا تغيّر أي سلوك قائم — تمنع تدهورًا مستقبليًا فقط.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULES_ROOT = PROJECT_ROOT / 'modules'

SENSITIVE_PRIMITIVE = re.compile(
    r'\b(subprocess\.(?:run|Popen|call|check_output|check_call)'
    r'|os\.system'
    r'|os\.(?:remove|unlink|rmdir)'
    r'|shutil\.rmtree'
    r'|pyautogui\.)\b'
)

GATE_USAGE = re.compile(
    r'import\s+luna_gate\b|from\s+luna_gate\s+import'
    r'|luna_gate\.require|luna_gate\.allow|luna_gate\.gate'
)

# قائمة استثناء مجمّدة بتاريخ 2026-12-13 (commit أساس المرحلة الأولى).
# قاعدة القائمة: لا تُضاف أسماء إليها أبدًا؛ الوحدة الجديدة الحساسة تمر عبر
# luna_gate. يُحذف الاسم فقط عند إصلاح الوحدة (مرورها بالبوابة).
GATE_EXEMPT_MODULES = [
    'learning/autonomous_learning.py',
    'learning/self_improvement.py',
    'core/lok_capabilities.py',
    'core/loky_foundation.py',
    'core/loky_daily_memory.py',
    'core/loky_extensions.py',
    'core/loky_group2.py',
    'core/loky_link.py',
    'core/loky_patch.py',
    'core/loky_plugin_runtime.py',
    'core/loky_safety_net.py',
    'core/loky_voice_services.py',
    'core/luna_google_calendar.py',
    'core/luna_oauth.py',
    'core/luna_windows_sandbox.py',
    'study/lok_audio_studio.py',
    'study/lok_podcast_studio.py',
    'study/loky_media_study_tools.py',
    'voice/service_manager.py',
]


def _module_files() -> list[Path]:
    return sorted(MODULES_ROOT.rglob('*.py'))


def _relative(p: Path) -> str:
    return p.relative_to(MODULES_ROOT).as_posix()


def test_sensitive_modules_without_gate_do_not_grow():
    """لا وحدة جديدة تنفذ primitives حساسة دون البوابة المركزية."""
    without_gate = []
    for path in _module_files():
        text = path.read_text(encoding='utf-8', errors='ignore')
        if SENSITIVE_PRIMITIVE.search(text) and not GATE_USAGE.search(text):
            without_gate.append(_relative(path))
    expected = sorted(GATE_EXEMPT_MODULES)
    grew = sorted(set(without_gate) - set(expected))
    assert not grew, (
        'وحدات جديدة تنفذ primitives حساسة دون luna_gate — يجب أن تمر عبر '
        f'البوابة المركزية، لا تُضاف إلى قائمة الاستثناء: {grew}')


def test_gate_exempt_list_stays_clean():
    """أسماء قائمة الاستثناء لا تبقى بعد شفائها — القائمة تتقلص فقط."""
    missing = []
    for rel in GATE_EXEMPT_MODULES:
        path = MODULES_ROOT / rel
        if not path.is_file():
            missing.append(rel)
            continue
        text = path.read_text(encoding='utf-8', errors='ignore')
        if not SENSITIVE_PRIMITIVE.search(text) or GATE_USAGE.search(text):
            missing.append(rel)
    assert not missing, (
        'أسماء في قائمة استثناء البوابة لم تعد مبررة — احذفها من القائمة '
        f'ولا تحافظ عليها: {missing}')


def test_foundation_has_no_circular_imports():
    """حزمة foundation (عقود النظام) خالية من الاستيراد الدائري."""
    graph: dict[str, set[str]] = {}
    for path in (MODULES_ROOT / 'foundation').glob('*.py'):
        name = f'foundation.{path.stem}'
        try:
            tree = ast.parse(path.read_text(encoding='utf-8', errors='ignore'))
        except SyntaxError:
            continue
        deps = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                if node.module.startswith('foundation.') or node.module == 'foundation':
                    deps.add(node.module)
            elif isinstance(node, ast.ImportFrom) and node.level > 0:
                parts = [a.name for a in node.names]
                base = node.module or parts[0]
                if '.' not in base:
                    deps.add(f'foundation.{base}')
        graph[name] = deps

    state: dict[str, int] = {}
    cycles: list[str] = []

    def visit(node: str, stack: list[str]) -> None:
        if state.get(node) == 1:
            cycles.append(' -> '.join(stack[stack.index(node):] + [node]))
            return
        if state.get(node) == 2:
            return
        state[node] = 1
        for dep in sorted(graph.get(node, ())):
            if dep in graph:
                visit(dep, stack + [node])
        state[node] = 2

    for node in sorted(graph):
        visit(node, [])
    assert not cycles, f'استيراد دائري داخل modules/foundation: {cycles}'
