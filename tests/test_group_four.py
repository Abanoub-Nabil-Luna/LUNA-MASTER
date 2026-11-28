import json
from loky_group4 import GroupFourServices, FEATURES

def test_group_four_switches_persist_and_do_not_overwrite_other_groups(tmp_path):
    p=tmp_path/'group_features.json'
    p.write_text(json.dumps({'groups':{'group1':False,'group2':True,'group3':False},'features':{'temporal_event_memory':False}}),encoding='utf-8')
    g=GroupFourServices(tmp_path)
    assert len(FEATURES)==8 and len(g.rows())==8
    g.set_group_enabled(False); g.set_enabled('causal_failure_diagnostics',False)
    data=json.loads(p.read_text(encoding='utf-8'))
    assert data['groups']['group1'] is False and data['groups']['group2'] is True and data['groups']['group3'] is False
    assert data['groups']['group4'] is False and data['features']['temporal_event_memory'] is False

def test_group_four_local_tools_and_feature_gates(tmp_path):
    g=GroupFourServices(tmp_path)
    assert g.command_center_status()['project']==tmp_path.name
    assert g.context_snapshot()['local_sources'] is not None
    rule=g.add_event_rule('نسخ احتياطي','قبل التحديث','اقترح إنشاء نسخة')
    assert rule['enabled'] is False and g.event_rules()[0]['id']==rule['id']
    checkpoint=g.save_task_checkpoint('مهمة','قيد التنفيذ')
    assert g.task_recovery_snapshot()[0]['id']==checkpoint['id']
    assert g.diagnose('ModuleNotFoundError: no module named x')['possible_causes']
    assert g.hud_status()['supported'] is False
    g.set_enabled('causal_failure_diagnostics',False)
    try: g.diagnose('error')
    except RuntimeError: pass
    else: raise AssertionError('disabled feature must be blocked')
