# -*- coding: utf-8 -*-
"""عقد استخراج أدوات الوكيل (المرحلة 3، دفعة 5).

يغطي: النقل الحرفي (AST)، عقد الربط الصارم (33 اسمًا)، انتقال حالتي الكسل
مع الوحدة، بقاء مواضع التثبيت في main، وبقاء الأدوات تعمل عبر الربط المتأخر.
بيئة Linux بلا PySide6 تكفي — الوحدة المستخرجة نقية بلا Qt.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN_SRC = (ROOT / 'main.py').read_text(encoding='utf-8')
AGENT_TOOLS_SRC = (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')

MOVED_FUNCS = (
    '_agent_link',
    '_luna_file_search_roots',
    '_luna_course_progress_store',
    '_get_luna_browser_agent',
    '_format_course_progress',
    '_build_agent_tools',
)
REQUIRED_NAMES = (
    'AGENT_JOBS', 'ARTIFACTS', 'AgentJobError', 'BASE_DIR', 'CAPABILITIES',
    'CourseProgressStore', 'INTEGRATIONS', 'JobResult', 'LOK',
    'MEDIA_STUDY', 'PARTIAL_FEATURES', 'PROJECT_WORKSPACES', 'SKILL_REGISTRY', 'STUDY_SUITE',
    'Tool', 'VOICE_SERVICES', 'WEB', '_luna_gate', '_search_user_files',
    'active_session', 'central_permission_description', 'ev_avatar',
    'math_tool_spec', 'proactive', 'save_memory',
    'LIFE_OS', 'PERSONAL_COACH', 'SCENARIO_LAB', 'FINANCE_VAULT',
    'IDEA_LAB', 'TIME_LEDGER', 'TIME_DAY_PLAN', 'TIME_SUGGEST',
)
LAZY_STATE = ('_LUNA_BROWSER_SESSIONS', '_LUNA_COURSE_PROGRESS')


def _top_level_funcs(src):
    tree = ast.parse(src)
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_moved_functions_live_in_agent_tools_module_not_main():
    mod_funcs = _top_level_funcs(AGENT_TOOLS_SRC)
    main_funcs = _top_level_funcs(MAIN_SRC)
    for name in MOVED_FUNCS:
        assert name in mod_funcs, f'{name} missing from agent_tools.py'
        assert name not in main_funcs, f'{name} still defined in main.py'


def test_lazy_state_moved_with_the_module():
    for name in LAZY_STATE:
        assert f'{name} = None' in AGENT_TOOLS_SRC, f'{name} cache missing from module'
        assert f'{name} = None' not in MAIN_SRC, f'{name} cache must not stay in main.py'
    import re as _re
    main_globals = _re.findall(rf'^{LAZY_STATE[0]}\b', MAIN_SRC, _re.M)
    assert not main_globals, 'lazy state must not be assigned in main.py'


def test_bind_contract_rejects_missing_and_extra():
    import importlib
    import sys
    for stale in [m for m in list(sys.modules) if m.startswith('modules.services')]:
        del sys.modules[stale]
    agent_tools = importlib.import_module('modules.services.agent_tools')
    full = {name: object() for name in REQUIRED_NAMES}
    agent_tools.bind(**full)
    assert set(agent_tools.bound()) == set(REQUIRED_NAMES)
    try:
        agent_tools.bind(**{k: v for k, v in list(full.items())[:-1]})
    except TypeError as exc:
        assert 'missing' in str(exc)
    else:
        raise AssertionError('bind accepted missing services')
    try:
        agent_tools.bind(**{**full, 'intruder': object()})
    except TypeError as exc:
        assert 'extra' in str(exc)
    else:
        raise AssertionError('bind accepted extra services')


def test_agent_link_uses_bound_path_helpers():
    import importlib
    import sys
    for stale in [m for m in list(sys.modules) if m.startswith('modules.services')]:
        del sys.modules[stale]
    agent_tools = importlib.import_module('modules.services.agent_tools')
    agent_tools.bind(**{name: object() for name in REQUIRED_NAMES})
    link = agent_tools._agent_link('/tmp/x.png', 'فتح')
    assert link.startswith('[[LOKY_LINK|فتح|') and link.endswith(']]')


def test_main_imports_and_binds_agent_tools_exactly_once():
    assert MAIN_SRC.count('from modules.services.agent_tools import bind as _bind_agent_tools_services') == 1
    assert MAIN_SRC.count('_bind_agent_tools_services(') == 1
    call_start = MAIN_SRC.index('_bind_agent_tools_services(AGENT_JOBS=')
    call_end = MAIN_SRC.index(')', call_start)
    call_text = MAIN_SRC[call_start:call_end]
    for name in REQUIRED_NAMES:
        assert f'{name}={name}' in call_text, f'{name} not bound in main.py'


def test_main_call_sites_survive_via_imported_names():
    assert '_build_agent_tools(privacy_local)' in MAIN_SRC
    assert '_agent_link(' in MAIN_SRC
    assert '_luna_file_search_roots(' in MAIN_SRC



def test_browser_sessions_close_when_chat_is_deleted_and_app_exits():
    assert "_close_luna_browser_agent(str(session.get('id', '') or ''))" in MAIN_SRC
    assert "app.aboutToQuit.connect(_close_all_luna_browser_agents)" in MAIN_SRC


def test_agent_browser_tools_use_the_current_chat_owner():
    assert "browser = _get_luna_browser_agent(job_owner)" in AGENT_TOOLS_SRC


def test_personal_services_are_bound_and_exposed_with_write_gates():
    for name in ("LIFE_OS", "PERSONAL_COACH", "SCENARIO_LAB", "FINANCE_VAULT",
                 "IDEA_LAB", "TIME_LEDGER", "TIME_DAY_PLAN", "TIME_SUGGEST"):
        assert f"{name}={name}" in MAIN_SRC
        assert f"'{name}'" in AGENT_TOOLS_SRC
    for tool_name in (
        "life_os_add_goal", "life_os_check_routine",
        "personal_coach_log_practice", "personal_coach_weekly_report",
        "decision_simulator_create", "decision_simulator_add_scenario",
        "finance_vault_grant_consent", "finance_vault_add_transaction",
        "finance_vault_monthly_report", "idea_lab_generate", "idea_lab_decide",
        "time_plan_today", "time_log_focus", "time_weekly_report",
    ):
        assert f"Tool('{tool_name}'" in AGENT_TOOLS_SRC
    assert "always_confirm=True, permission='fs_write'" in AGENT_TOOLS_SRC
    assert "always_confirm=True, permission='privacy_read'" in AGENT_TOOLS_SRC


def test_finance_vault_is_initialized_locked_in_per_user_data_root():
    assert "FINANCE_VAULT = FinanceVault(_PERSONAL_DATA_DIR)" in MAIN_SRC
    assert "grant_consent" not in MAIN_SRC
    assert "LOCALAPPDATA" in MAIN_SRC and "VEIO' / 'personal" in MAIN_SRC
    assert "VEIO_DATA_HOME" in MAIN_SRC
    assert "FINANCE_VAULT" in MAIN_SRC


def test_creative_time_services_are_initialized_from_gitignored_local_stores():
    assert "IDEA_LAB = IdeaLab(_PERSONAL_DATA_DIR / 'creative_ideas.json')" in MAIN_SRC
    assert "TIME_LEDGER = TimeLedger(_PERSONAL_DATA_DIR / 'time_ledger.json')" in MAIN_SRC
    assert "TIME_DAY_PLAN=_time_day_plan" in MAIN_SRC
    assert "TIME_SUGGEST=_time_suggest" in MAIN_SRC
    assert "LOK.load_tasks()" in AGENT_TOOLS_SRC
