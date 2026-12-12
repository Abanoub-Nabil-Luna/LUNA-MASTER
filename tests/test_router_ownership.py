# -*- coding: utf-8 -*-
"""حارس ملكية توجيه النماذج — المسار الوحيد (المرحلة 3).

قرار المالك D-06/1: مسار التشغيل الفعلي هو `lok_model_router.ModelRouter`
(من_env، Gemini أساسي + محلي احتياط). هذا الاختبار يحرس:
- main.py يستخدم ModelRouter.from_env مرة واحدة بلا مسار ثانٍ.
- لا وحدة إنتاج تستورد `loky_providers.ProviderRouter` (إعداداته الافتراضية
  مختلفة — استخدامه الموازي يغيّر الموديل فعليًا بلا قرار مالك).
- `loky_v5_auto_router.should_route_to_agent` مصنف نوايا محلي بلا شبكة —
  ليس موجّه مزودين ولا ينشئ اتصالًا.
- حالة المزود/الموديل الافتراضية تأتي من .env/قرار المالك — هذا الملف
  لا يثبّت أسماء موديلات ولا يغيّرها.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROD_ROOTS = [ROOT / 'main.py'] + list((ROOT / 'modules').rglob('*.py'))
PROVIDER_ROUTER_MODULE = 'loky_providers'


def _imports_of(tree: ast.AST, module_name: str) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names
                         if alias.name.split('.')[0] == module_name)
        elif isinstance(node, ast.ImportFrom):
            if (node.module or '').split('.')[0] == module_name:
                found.append(node.module or '')
    return found


def _parse(path: Path) -> ast.AST:
    return ast.parse(path.read_text(encoding='utf-8'))


def test_main_uses_model_router_from_env_exactly_once():
    main = ROOT / 'main.py'
    src = main.read_text(encoding='utf-8')
    assert src.count('MODEL_ROUTER = ModelRouter.from_env()') == 1
    tree = _parse(main)
    assert _imports_of(tree, PROVIDER_ROUTER_MODULE) == [], \
        'main.py must not import the parallel ProviderRouter'
    assert 'ProviderRouter' not in src


def test_no_production_module_imports_parallel_provider_router():
    offenders: list[str] = []
    for path in PROD_ROOTS:
        if path.name == PROVIDER_ROUTER_MODULE + '.py':
            continue
        try:
            tree = _parse(path)
        except SyntaxError:
            continue
        if _imports_of(tree, PROVIDER_ROUTER_MODULE):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == [], \
        f'parallel provider routing imports found (single-owner rule): {offenders}'


def test_auto_router_is_local_intent_classifier_only():
    import sys
    sys.path.insert(0, str(ROOT / 'modules' / 'core'))
    from loky_v5_auto_router import should_route_to_agent
    assert callable(should_route_to_agent)
    assert should_route_to_agent('صباح الخير يا لونا') is False
    assert should_route_to_agent('ابحثي في الملفات عن عقد VEIO') is True
    assert should_route_to_agent('hello', has_attachments=True) is False


def test_provider_router_module_documents_non_runtime_status():
    doc = (ROOT / 'modules' / 'core' / 'providers' / 'loky_providers.py').read_text(encoding='utf-8')
    assert 'ليست مسار التشغيل الفعلي' in doc
    assert 'D-06/1' in doc
