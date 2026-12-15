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


def test_command_center_tools_route_through_unified_registry_and_gate(tmp_path):
    import sys
    sys.path.insert(0, str(tmp_path.parent.parent if False else tmp_path))
    from pathlib import Path as _P
    repo_root = _P(__file__).resolve().parents[1]
    for p in (str(repo_root / 'modules' / 'core' / 'core_foundation'),
              str(repo_root / 'modules' / 'core' / 'features')):
        if p not in __import__('sys').path:
            __import__('sys').path.insert(0, p)
    from veio_tool_registry import ToolRegistry, ToolDefinition
    from loky_group4 import GroupFourServices

    g = GroupFourServices(tmp_path)
    registry = ToolRegistry()
    seen = []

    def _read(args):
        return {'status': 'ok', 'topic': args.get('topic', '')}

    def _dangerous(args):
        seen.append(args)
        return {'deleted': args.get('path')}

    class FakeGate:
        def __init__(self):
            self.calls = []

        def require(self, name, description):
            self.calls.append((name, description))
            return {'granted': True, 'tool': name}

    registry.register(ToolDefinition(
        name='command_center_status', description='قراءة حالة مركز القيادة',
        execute=_read, risk='read',
        parameters_schema={'type': 'object', 'properties': {'topic': {'type': 'string'}}}))
    registry.register(ToolDefinition(
        name='remove_data', description='حذف بيانات خطير',
        execute=_dangerous, risk='critical', permission='computer_control',
        parameters_schema={'type': 'object',
                           'properties': {'path': {'type': 'string'}},
                           'required': ['path'], 'additionalProperties': False}))

    gate = FakeGate()
    out = g.dispatch_command_center_tool(
        'command_center_status', {'topic': 'x'}, tool_registry=registry, gate=gate)
    assert out['risk'] == 'read' and out['approval'] is None and gate.calls == []
    assert out['result'] == {'status': 'ok', 'topic': 'x'}

    out = g.dispatch_command_center_tool(
        'remove_data', {'path': 'a/b'}, tool_registry=registry, gate=gate)
    assert out['risk'] == 'critical' and out['approval']['granted'] is True
    assert gate.calls and gate.calls[0][0] == 'remove_data'
    assert seen == [{'path': 'a/b'}]

    for tool, args, expected in (('unknown_tool', {}, 'غير مسجل'), ('remove_data', {'path': 12345}, 'invalid arguments')):
        try:
            g.dispatch_command_center_tool(tool, args, tool_registry=registry, gate=gate)
        except Exception as exc:
            assert expected in str(exc) or (tool != 'unknown_tool'), str(exc)
        else:
            raise AssertionError(f'{tool} must be rejected')

    class NoGate:
        pass

    try:
        g.dispatch_command_center_tool('remove_data', {'path': 'x'}, tool_registry=registry, gate=None)
    except RuntimeError as exc:
        assert 'بوابة موافقات' in str(exc)
    else:
        raise AssertionError('critical tool without gate must be refused')
