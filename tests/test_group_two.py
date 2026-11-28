import json
from pathlib import Path
import pytest
from loky_group2 import GroupTwoServices, FEATURES


def make(tmp_path):
    return GroupTwoServices(tmp_path)


def test_all_twelve_group_two_features_have_individual_switches(tmp_path):
    svc=make(tmp_path)
    assert len(svc.rows()) == 12
    for row in svc.rows():
        assert row['enabled'] is True
        svc.set_enabled(row['key'], False)
        assert svc.enabled(row['key']) is False
        svc.set_enabled(row['key'], True)
    persisted=json.loads((tmp_path/'group_features.json').read_text(encoding='utf-8'))
    assert len(persisted['features']) == 12


def test_group_switches_are_persisted_and_do_not_delete_feature_settings(tmp_path):
    svc=make(tmp_path)
    svc.set_enabled('personal_tutor',False)
    svc.set_group_enabled('group2',False)
    assert not svc.enabled('personal_tutor')
    svc.set_group_enabled('group2',True)
    assert not svc.enabled('personal_tutor')
    assert svc.data['groups']['group1'] is True


def test_disabled_feature_refuses_execution(tmp_path):
    svc=make(tmp_path); svc.set_enabled('decision_simulation',False)
    with pytest.raises(RuntimeError):
        svc.simulate_decision('اختيار','أ\nب'.splitlines())


def test_decision_simulation_never_executes_an_option(tmp_path):
    svc=make(tmp_path)
    result=svc.simulate_decision('اختيار بديل',['البديل الأول','البديل الثاني'])
    assert len(result['النتائج']) == 2
    assert 'لم يتم تنفيذ' in result['تنبيه']


def test_workspace_manager_creates_only_inside_workspaces(tmp_path):
    svc=make(tmp_path)
    result=svc.workspace_create('مشروعي')
    assert Path(result['path']).is_dir()
    assert (tmp_path/'workspaces'/'مشروعي').is_dir()
    with pytest.raises(ValueError): svc.workspace_create('../outside')


def test_security_guard_reports_known_risky_patterns(tmp_path):
    result=make(tmp_path).security_scan('api_key=abc123')
    assert result['findings']


def test_personal_tutor_and_creative_studio_return_usable_outlines(tmp_path):
    svc=make(tmp_path)
    assert len(svc.tutor_lesson('بايثون')['steps']) >= 4
    assert len(svc.creative_outline('فكرة فيديو')['outline']) >= 4


def test_project_manager_persists_projects(tmp_path):
    svc=make(tmp_path)
    svc.project_create('مشروع تجريبي','بناء تطبيق')
    assert svc.project_list()[0]['name'] == 'مشروع تجريبي'


def test_tone_adaptation_uses_existing_assistant_profiles(tmp_path):
    from lok_assistant_profiles import AssistantProfileManager
    profiles=AssistantProfileManager(tmp_path)
    svc=GroupTwoServices(tmp_path, profiles=profiles)
    result=svc.set_tone('ودود')
    assert result['النمط الداخلي'] == 'companion'
    assert profiles.current == 'companion'
