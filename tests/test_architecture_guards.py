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
    # عمال الخلفية المستخرجة من main.py حرفيًا (المرحلة الثالثة دفعة 1) —
    # نفس الكود الذي كان داخل main.py بلا تغيير؛ الحارس يمنع النمو عن ذلك.
    'workers/background.py',
    'learning/autonomous_learning.py',
    'learning/self_improvement.py',
    'core/core_foundation/lok_capabilities.py',
    'core/core_foundation/loky_foundation.py',
    'core/memory/loky_daily_memory.py',  # منقولة إلى مجال memory (دفعة 6)
    'core/integrations/loky_extensions.py',
    'core/features/loky_group2.py',
    'core/integrations/loky_link.py',
    'core/features/loky_patch.py',
    'core/integrations/loky_plugin_runtime.py',
    'core/safety/loky_safety_net.py',
    'core/core_voice/loky_voice_services.py',
    'core/integrations/luna_google_calendar.py',
    'core/integrations/luna_oauth.py',
    'core/agents/luna_windows_sandbox.py',
    'study/lok_audio_studio.py',
    'study/lok_podcast_studio.py',
    'study/loky_media_study_tools.py',
    'voice/service_manager.py',
]

# وحدات ما زال فيها أنماط أسرار خاصة (تنظيف/كشف) — تُهاجر تدريجيًا إلى
# modules/foundation/secrets.py في دفعات المرحلة الثانية. القائمة تتقلص فقط:
# يُحذف الاسم عند هجرة الوحدة، ولا يُضاف إليه اسم جديد أبدًا.
SECRET_PATTERN_EXEMPT_MODULES = [
    'main.py',  # fallback دفاعي لمعالج الانهيار المبكر (قبل توفر الاستيرادات)
    'core/providers/lok_web.py',
    'core/core_foundation/loky_error_log.py',
    'core/features/loky_finetuning.py',
    'core/features/loky_group6.py',
    'core/memory/loky_memory_factory.py',  # منقولة إلى مجال memory (دفعة 7)
    'core/memory/loky_memory_plus.py',  # منقولة إلى مجال memory (دفعة 6)
    'core/agents/loky_windows_native.py',
    'foundation/logging_setup.py',
    'integration/loky_mcp_client.py',
]

# أشكال التوكينات المعروفة — وجودها في re.compile خارج foundation/secrets.py
# يعني نظام تنظيف/كشف متفرقًا (يمنعه هذا الحارس).
_SECRET_TOKEN_MARKER = re.compile(
    r'gsk_|AKIA|AIza[0-9]|xox[bpars]|gh\[pousr\]|gh[pros]_'
    r'|sk-\[A-Za-z|PRIVATE KEY|Bearer\\s'
)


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


_RE_PATTERN_CALLS = {'compile', 'sub', 'search', 'match', 'fullmatch',
                     'findall', 'finditer', 'split'}


def _secret_pattern_hits(rel_path: str) -> list[int]:
    """أرقام أسطر أنماط سر داخل نداءات re في ملف — بلا دلالة على القيم."""
    path = MODULES_ROOT / rel_path
    if not path.is_file():
        path = PROJECT_ROOT / rel_path
    if not path.is_file():
        return []
    source = path.read_text(encoding='utf-8-sig', errors='ignore')
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in _RE_PATTERN_CALLS:
            args = node.args
            if args and isinstance(args[0], ast.Constant) \
                    and isinstance(args[0].value, str) \
                    and _SECRET_TOKEN_MARKER.search(args[0].value):
                lines.append(node.lineno)
    return lines


def test_no_new_secret_pattern_implementations():
    """لا وحدة جديدة تُنشئ أنماط أسرار خاصة — المصدر الوحيد foundation.secrets."""
    offenders = []
    scan_root = MODULES_ROOT
    for path in sorted(scan_root.rglob('*.py')):
        rel = path.relative_to(MODULES_ROOT).as_posix()
        if rel in SECRET_PATTERN_EXEMPT_MODULES or rel == 'foundation/secrets.py':
            continue
        if _secret_pattern_hits(rel):
            offenders.append(rel)
    for rel in ('main.py', 'control_tower_app.py', 'control_tower_cli.py',
                'lok_ui_kit.py'):
        if rel not in SECRET_PATTERN_EXEMPT_MODULES and _secret_pattern_hits(rel):
            offenders.append(rel)
    assert not offenders, (
        'وحدات جديدة بأنماط أسرار خاصة — استورد من modules/foundation/secrets.py '
        f'(TOKEN_PATTERNS / scrub_text)، لا تنشئ نمطًا جديدًا: {offenders}')


def test_secret_pattern_exempt_list_stays_clean():
    """أسماء قائمة استثناء أنماط الأسرار تُحذف عند هجرة الوحدة — تتقلص فقط."""
    unjustified = []
    for rel in SECRET_PATTERN_EXEMPT_MODULES:
        if not _secret_pattern_hits(rel):
            unjustified.append(rel)
    assert not unjustified, (
        'وحدات في قائمة استثناء أنماط الأسرار لم تعد تحتوي أنماطًا — '
        f'احذفها من القائمة ولا تحافظ عليها: {unjustified}')
