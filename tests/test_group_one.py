import json
from pathlib import Path

from loky_foundation import LOKYFoundation
from lok_capabilities import BackupManager
from lok_assistant_profiles import AssistantProfileManager
from loky_group1 import GroupOneServices


def make_service(tmp_path):
    foundation = LOKYFoundation(tmp_path)
    profiles = AssistantProfileManager(tmp_path)
    return GroupOneServices(tmp_path, foundation, BackupManager(tmp_path), profiles), foundation


def test_model_provider_registry_persists_without_secret(tmp_path):
    svc, _ = make_service(tmp_path)
    row = svc.add_model('Example', 'model-a', 'https://api.example.test', 'EXAMPLE_API_KEY')
    assert svc.list_models()[0]['id'] == row['id']
    assert 'secret' not in json.dumps(row).lower()
    assert svc.remove_model(row['id'])


def test_compound_task_creates_and_runs_allowlisted_action(tmp_path):
    svc, _ = make_service(tmp_path)
    task = svc.create_compound_task('system check', 'system.status')
    result = svc.run_task_step(task['id'])
    assert result['status'] == 'completed'


def test_skill_registry_and_replay(tmp_path):
    svc, _ = make_service(tmp_path)
    skill = svc.register_skill('System report', 'Read-only system status', 'system.status')
    result = svc.run_skill(skill['id'])
    assert 'حالة الأنظمة' in result
    assert svc.list_skills()[0]['runs'] == 1


def test_skill_registry_rejects_untrusted_action(tmp_path):
    svc, _ = make_service(tmp_path)
    try:
        svc.register_skill('unsafe', 'not allowed', 'python.exec')
    except ValueError:
        pass
    else:
        raise AssertionError('unsafe action accepted')


def test_computer_snapshot_is_read_only_shape(tmp_path):
    svc, _ = make_service(tmp_path)
    result = svc.computer_snapshot()
    assert 'available' in result and 'processes' in result


def test_backup_create_and_restore_requires_confirmation(tmp_path):
    svc, _ = make_service(tmp_path)
    (tmp_path / 'sample.txt').write_text('original', encoding='utf-8')
    archive = svc.create_backup()
    assert Path(archive).exists()
    try:
        svc.restore_backup(archive, confirmed=False)
    except PermissionError:
        pass
    else:
        raise AssertionError('restore should require explicit confirmation')


def test_specialist_selection_and_knowledge_graph(tmp_path):
    svc, foundation = make_service(tmp_path)
    foundation.memory.add('first note', tags=['project-x'])
    foundation.memory.add('second note', tags=['project-x'])
    assert svc.select_specialist('analyst')
    graph = svc.knowledge_graph()
    assert graph['node_count'] == 2 and graph['edge_count'] >= 1


def test_skill_factory_creates_registered_safe_package(tmp_path):
    svc, _ = make_service(tmp_path)
    package = svc.create_skill_package('Factory skill', 'A safe search skill', 'memory.search')
    assert package['execution_policy'] == 'allowlisted-handler-only'
    assert svc.list_skills()[0]['name'] == 'Factory skill'


def test_compound_task_supports_ordered_multiple_steps(tmp_path):
    svc, _ = make_service(tmp_path)
    task = svc.create_compound_task('two step check', steps=[
        {"id": "one", "title": "status", "action": "system.status", "risk": "low"},
        {"id": "two", "title": "resources", "action": "runtime.snapshot", "depends_on": ["one"], "risk": "low"},
    ])
    first = svc.run_task_step(task['id'], 'one')
    second = svc.run_task_step(task['id'], 'two')
    assert first['status'] == 'completed' and second['status'] == 'completed'


def test_group_one_individual_feature_switch_blocks_operations(tmp_path):
    import json
    from loky_group1 import GroupOneServices
    class Dummy: pass
    g=GroupOneServices(tmp_path, Dummy(), Dummy(), Dummy())
    path=tmp_path/'group_features.json'
    path.write_text(json.dumps({'groups':{'group1':True},'features':{'g1_model_provider_manager':False}}),encoding='utf-8')
    try: g.list_models()
    except RuntimeError: pass
    else: raise AssertionError('disabled group-one feature must be blocked')


def test_provider_registry_can_activate_supported_non_groq_provider(tmp_path):
    svc, _ = make_service(tmp_path)
    row = svc.add_model('OpenAI', 'gpt-example', 'https://api.openai.com/v1', 'OPENAI_API_KEY')
    selected = svc.activate_model(row['id'])
    assert selected['provider'] == 'OpenAI'
    assert svc.list_models()[0]['active'] is True
