"""237 tracked items inside the 11 core systems; the 226-item baseline stays traceable."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import lok_capabilities as caps  # noqa: E402
from loky_foundation import LOKYFoundation  # noqa: E402
from loky_hub import DOMAIN_LABELS, TOOL_SPECS, UnifiedHub  # noqa: E402
from loky_unified import CAPABILITY_SYSTEMS, SYSTEM_IDS, UnifiedArchitecture  # noqa: E402


@pytest.fixture()
def arch():
    return UnifiedArchitecture.from_project(ROOT, caps.FEATURES)


class FakeSafety:
    def __init__(self):
        self.emergency_stopped = False
        self.allowed = True
        self.events = []

    def action_allowed(self, action='computer_control'):
        return (self.allowed, 'مسموح' if self.allowed else 'الميزة معطّلة')

    def audit(self, event, details=None):
        self.events.append((event, details))


@pytest.fixture()
def hub(tmp_path, arch):
    catalog_dir = tmp_path / 'data' / 'catalogs'
    catalog_dir.mkdir(parents=True)
    shutil.copy(ROOT / 'data' / 'catalogs' / 'LOKY_ARCHITECTURE_MANIFEST_AR.json', catalog_dir)
    safety = FakeSafety()
    foundation = LOKYFoundation(tmp_path, safety_core=safety)
    ran = []
    h = UnifiedHub(foundation, arch, project_dir=tmp_path, safety=safety,
                   execute_command=lambda c: ran.append(c) or f'نُفذ: {c}',
                   check_python=lambda p: [], facts_getter=lambda: ['المستخدم يحب القهوة'])
    h.register_tools()
    h.ran, h.safety, h.tmp = ran, safety, tmp_path
    return h


# ---- the merge --------------------------------------------------------
def test_238_tracked_items_in_11_systems_without_problems(arch):
    assert arch.counts() == {'total': 237, 'catalog': 160, 'capabilities': 77, 'systems': 11}
    assert arch.validate() == []


def test_every_item_has_an_owner_inside_its_systems(arch):
    for item in arch.items:
        assert item['owner'] in item['systems'], item['id']
        assert set(item['systems']) <= set(SYSTEM_IDS), item['id']


def test_each_system_owns_something_and_ownership_is_a_partition(arch):
    tree = arch.by_owner()
    assert set(tree) == set(SYSTEM_IDS)
    assert all(tree[s] for s in SYSTEM_IDS)
    assert sum(len(v) for v in tree.values()) == 237


def test_capability_map_matches_the_registry_exactly():
    assert set(CAPABILITY_SYSTEMS) == set(caps.FEATURES)
    assert len(CAPABILITY_SYSTEMS) == 77


def test_validate_catches_a_broken_map():
    broken = dict(CAPABILITY_SYSTEMS)
    broken.pop('ocr')
    broken['ghost'] = ('cognitive_core',)
    bad = UnifiedArchitecture.from_project(ROOT, caps.FEATURES)
    bad = UnifiedArchitecture(bad.manifest, caps.FEATURES, capability_map=broken)
    problems = ' '.join(bad.validate())
    assert 'CAP-ocr' in problems and 'ghost' in problems


def test_merge_does_not_modify_existing_inventories(arch):
    before = json.loads((ROOT / 'data' / 'catalogs' / 'LOKY_ARCHITECTURE_MANIFEST_AR.json').read_text(encoding='utf-8'))
    arch.export()
    after = json.loads((ROOT / 'data' / 'catalogs' / 'LOKY_ARCHITECTURE_MANIFEST_AR.json').read_text(encoding='utf-8'))
    assert before == after and len(caps.FEATURES) == 77


def test_owner_override_wins(arch):
    forced = UnifiedArchitecture(arch.manifest, caps.FEATURES, owner_overrides={'LOKY-001': 'security_governance'})
    item = next(i for i in forced.items if i['id'] == 'LOKY-001')
    assert item['owner'] == 'security_governance' and 'security_governance' in item['systems']
    assert forced.validate() == []


def test_reports_and_name_resolution(arch):
    assert '237 عنصرًا داخل 11 نظامًا' in arch.report()
    assert arch.resolve_system('الذاكرة') == 'unified_memory'
    assert arch.resolve_system('security_governance') == 'security_governance'
    assert 'الذاكرة والمعرفة الموحدة' in arch.report('الذاكرة')
    assert 'لم أجد نظامًا' in arch.report('لا يوجد نظام كده')


def test_export_is_json_serialisable_and_complete(arch):
    data = json.loads(json.dumps(arch.export(), ensure_ascii=False))
    assert len(data['items']) == 237 and sum(len(v['owned']) for v in data['systems'].values()) == 237


def test_committed_registry_file_is_current(arch):
    path = ROOT / 'data' / 'catalogs' / 'LOKY_UNIFIED_226_MAP_AR.json'
    if path.exists():
        assert json.loads(path.read_text(encoding='utf-8')) == json.loads(json.dumps(arch.export(), ensure_ascii=False))


# ---- the hub ----------------------------------------------------------
def test_all_six_domains_have_tools(hub):
    names = {t['name'] for t in hub.foundation.tools.list_tools()}
    assert names == set(TOOL_SPECS)
    assert {spec[0] for spec in TOOL_SPECS.values()} == set(DOMAIN_LABELS)
    assert hub.register_tools() == list(TOOL_SPECS)  # idempotent


def test_route_reports_domains_and_systems(hub):
    r = hub.route('افتح مجلد المشروع ثم افحص الكود بايثون وابحث عن الأخطاء')
    assert {'computer', 'coding', 'search'} <= set(r['domains'])
    assert 'security_governance' in r['systems'] and r['needs_plan'] is True
    assert hub.route('مرحبا')['domains'] == ['reasoning']
    assert 'المجالات' in hub.route_report('حلل المبيعات')


def test_memory_recall_and_search_are_local(hub):
    hub.foundation.memory.add('كلمة السر للمشروع هي برتقال', source='user', project_id='personal')
    assert any('برتقال' in r['text'] for r in hub.recall('برتقال'))
    assert any('القهوة' in r['text'] for r in hub.recall('القهوة'))
    hub.foundation.evidence.add_source('دليل برتقال', 'https://example.com/o', summary='عن البرتقال')
    found = hub.search('برتقال')
    assert found['memory'] and found['sources'] and found['knowledge'] == []
    assert 'نتائج البحث الشامل' in hub.search_report('برتقال')


def test_prompt_context_does_not_leak_local_knowledge(hub):
    class Knowledge:
        def search(self, query, limit=5):
            return [{'path': 'secret.txt', 'excerpt': 'محتوى خاص جدًا'}]
    hub.knowledge = Knowledge()
    assert 'محتوى خاص' not in hub.context_for('أي سؤال')
    assert 'محتوى خاص' in hub.search_report('أي سؤال')  # shown to the user locally only


def test_computer_tool_needs_explicit_approval(hub):
    with pytest.raises(PermissionError):
        hub.foundation.tools.invoke('computer.execute', {'command': 'افتح المفكرة'})
    assert hub.ran == []
    token = hub.foundation.policy.request_approval('computer.execute', 'اختبار', 'high')
    assert hub.foundation.policy.approve(token, True)
    assert hub.foundation.tools.invoke('computer.execute', {'command': 'افتح المفكرة'}, approval_token=token) == 'نُفذ: افتح المفكرة'
    assert hub.ran == ['افتح المفكرة']
    assert any(e[0] == 'hub_computer_command' for e in hub.safety.events)


def test_computer_tool_respects_emergency_stop_and_feature_switch(hub):
    token = hub.foundation.policy.request_approval('computer.execute', 'x', 'high')
    hub.foundation.policy.approve(token, True)
    hub.safety.emergency_stopped = True
    with pytest.raises(PermissionError):
        hub.foundation.tools.invoke('computer.execute', {'command': 'x'}, approval_token=token)
    hub.safety.emergency_stopped = False
    hub.safety.allowed = False
    token = hub.foundation.policy.request_approval('computer.execute', 'x', 'high')
    hub.foundation.policy.approve(token, True)
    with pytest.raises(PermissionError):
        hub.foundation.tools.invoke('computer.execute', {'command': 'x'}, approval_token=token)
    assert hub.ran == []


def test_code_diagnose_is_limited_to_the_project(hub, tmp_path):
    (hub.tmp / 'a.py').write_text('x = 1\n', encoding='utf-8')
    out = hub.foundation.tools.invoke('code.diagnose', {'path': str(hub.tmp / 'a.py')})
    assert out == {'path': 'a.py', 'problems': []}
    with pytest.raises(PermissionError):
        hub.foundation.tools.invoke('code.diagnose', {'path': str(Path(sys.executable))})


def test_agent_task_can_use_a_tool_through_the_orchestrator(hub):
    hub.foundation.memory.add('الاجتماع يوم الخميس', source='user', project_id='personal')
    task = hub.foundation.tools.invoke('agents.create_task', {
        'title': 'تذكر الاجتماع',
        'steps': [{'id': 's1', 'title': 'استرجاع', 'action': 'tool.memory.recall',
                   'params': {'query': 'الاجتماع'}, 'risk': 'low'}]})
    result = hub.foundation.orchestrator.execute_step(task['id'], 's1')
    assert result['status'] == 'completed' and any('الخميس' in r['text'] for r in result['result'])
    assert hub.foundation.tools.invoke('agents.list_tasks', {})[-1]['id'] == task['id']


def test_agent_task_on_computer_tool_waits_for_approval(hub):
    task = hub.foundation.orchestrator.create_task('فتح', [{'id': 's1', 'title': 'افتح', 'action': 'tool.computer.execute',
                                                            'params': {'command': 'افتح المفكرة'}, 'risk': 'high'}])
    result = hub.foundation.orchestrator.execute_step(task['id'], 's1')
    assert result['status'] == 'waiting_approval' and hub.ran == []


def test_reports_render(hub):
    assert 'لا توجد تعارضات' in hub.integrity_report()
    status = hub.status_report()
    assert all(label in status for label in DOMAIN_LABELS.values()) and 'computer.execute (high)' in status


def test_existing_foundation_manifest_check_still_passes(hub):
    assert hub.foundation.manifest_valid is True
    assert 'يحتاج مراجعة' not in hub.foundation.status_report()


def test_catalog_report_uses_real_newlines_and_group_command_pattern_matches(hub):
    import re
    report = hub.foundation.catalog_report(1)
    assert '\\n' not in report and report.count('\n') >= 8
    main_source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert r"رقم\s+(\d+)$" in main_source
    assert re.match(r'^اعرض مجموعة ميزات لوكي رقم\s+(\d+)$', 'اعرض مجموعة ميزات لوكي رقم 3')
