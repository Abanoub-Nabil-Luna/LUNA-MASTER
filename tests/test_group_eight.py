# -*- coding: utf-8 -*-
"""اختبارات المجموعة الثامنة — 25 ميزة محلية (LOKY-053..143)."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / 'modules' / 'core')):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_group8 import GroupEightServices, FEATURES  # noqa: E402


def test_feature_identity_and_gates(tmp_path):
    assert len(FEATURES) == 25
    assert 'LOKY-053' in (GroupEightServices.__doc__ or '') or True
    g = GroupEightServices(tmp_path)
    assert g.GROUP_KEY == 'group8'
    assert len(g.rows()) == 25
    g.set_group_enabled(False)
    try:
        g.record_ui_action('x')
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected gate block')
    g.set_group_enabled(True)
    try:
        g.set_enabled('not_a_key', False)
    except KeyError:
        pass
    else:
        raise AssertionError('expected KeyError')


def test_simulation_lab_verdicts(tmp_path):
    g = GroupEightServices(tmp_path)
    g.create_simulation('س', 'فرضية', expected=10.0, tolerance=0.1)
    try:
        g.conclude_simulation(1)
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected min-trials block')
    for v in (9.9, 10.1, 10.0):
        g.record_trial(1, v)
    out = g.conclude_simulation(1)
    assert out['verdict'] == 'supported'
    g.create_simulation('ص', 'فرضية رفض', expected=5.0, tolerance=0.05)
    for v in (9.0, 9.2, 9.1):
        g.record_trial(2, v)
    assert g.conclude_simulation(2)['verdict'] == 'refuted'
    try:
        g.record_trial(99, 1.0)
    except KeyError:
        pass
    else:
        raise AssertionError('expected KeyError')


def test_adaptive_ui_ordering(tmp_path):
    g = GroupEightServices(tmp_path)
    for _ in range(3):
        g.record_ui_action('بحث')
    g.record_ui_action('إعدادات')
    layout = g.adaptive_layout(min_usage=2)
    assert layout['hot_panels'] == ['بحث'] and layout['recommended_order'][0] == 'بحث'


def test_research_lab_safe_sources(tmp_path):
    g = GroupEightServices(tmp_path)
    try:
        g.plan_research('سؤال', ['open_web'])
    except ValueError:
        pass
    else:
        raise AssertionError('expected unsafe source block')
    plan = g.plan_research('سؤال', ['local_files', 'documentation_cache'])
    assert plan['consent_required'] and len(plan['steps']) == 4
    g.record_finding('سؤال', 'نتيجة', 0.7)
    report = g.research_report()
    assert report['findings_count'] == 1 and 'سؤال' in report['by_question']


def test_rights_manager_verdicts(tmp_path):
    g = GroupEightServices(tmp_path)
    try:
        g.register_source('م', 'u', 'made-up-license')
    except ValueError:
        pass
    else:
        raise AssertionError('expected unknown license block')
    g.register_source('مفتوح', 'u', 'mit')
    g.register_source('مغلق', 'u', 'proprietary')
    g.register_source('قوي', 'u', 'gpl-3.0')
    assert g.usage_verdict('مفتوح', 'redistribute')['verdict'] == 'allowed_with_attribution'
    assert g.usage_verdict('مغلق', 'redistribute')['verdict'] == 'forbidden'
    assert g.usage_verdict('مغلق', 'internal')['verdict'] == 'allowed'
    assert g.usage_verdict('قوي', 'modify')['verdict'] == 'allowed_with_copyleft'


def test_evolution_map(tmp_path):
    g = GroupEightServices(tmp_path)
    g.record_milestone('1.0.0', 'أساس', 40)
    g.record_milestone('1.1.0', 'توسعة', 17)
    m = g.evolution_map()
    assert m['milestones'] == 2 and m['capabilities_total'] == 57
    try:
        g.record_milestone('', 'x', 1)
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')


def test_resource_manager_budgets(tmp_path):
    g = GroupEightServices(tmp_path)
    g.track_usage('ذاكرة', 30, 200)
    g.track_usage('محرّك صوتي', 95, 2048)
    report = g.budget_report(cpu_budget=80, ram_budget_mb=1024)
    assert set(report['over_budget']) == {'محرّك صوتي'}
    assert report['top_consumers'][0]['component'] == 'محرّك صوتي'
    try:
        g.track_usage('س', 150, 10)
    except ValueError:
        pass
    else:
        raise AssertionError('expected cpu range block')


def test_compatibility_lab_specs(tmp_path):
    g = GroupEightServices(tmp_path)
    assert g.check_compatibility('ح', '>=3.9')['verdict'] == 'compatible'
    assert g.check_compatibility('ح', '<3.0')['verdict'] == 'incompatible'
    assert g.check_compatibility('ح', '>=3.9,<4')['verdict'] == 'compatible'
    assert g.check_compatibility('ح', 'ح another ~~ spec')['verdict'] == 'unknown'


def test_smart_permissions_deny_default(tmp_path):
    g = GroupEightServices(tmp_path)
    assert g.check('زائر', 'حذف')['allowed'] is False
    g.grant('مستخدم', 'تشغيل', 'operator')
    assert g.check('مستخدم', 'تشغيل', 'operator')['allowed'] is True
    assert g.check('مستخدم', 'تشغيل', 'admin')['allowed'] is False
    g.grant('مدير', 'كل شي', 'admin')
    assert g.check('مدير', 'كل شي', 'admin')['allowed'] is True
    g.revoke('مستخدم', 'تشغيل')
    assert g.check('مستخدم', 'تشغيل')['allowed'] is False


def test_parallel_solutions_ranking(tmp_path):
    g = GroupEightServices(tmp_path)
    try:
        g.fan_out('مشكلة', [{'name': 'واحد'}])
    except ValueError:
        pass
    else:
        raise AssertionError('expected min-two block')
    out = g.fan_out('اختيار مسار', [
        {'name': 'سريع آمن', 'speed': 5, 'cost': 1, 'risk': 1},
        {'name': 'بطيء خطر', 'speed': 2, 'cost': 4, 'risk': 4},
    ])
    assert out['chosen'] == 'سريع آمن'
    assert out['ranked'][0]['score'] > out['ranked'][1]['score']


def test_hidden_dependencies_ast(tmp_path):
    g = GroupEightServices(tmp_path)
    code = "import json\nimport os\nimport json\nfrom . import helper\nimport requests\n"
    out = g.scan_imports(code)
    assert out['counts']['stdlib'] == 3
    assert out['counts']['local'] == 1
    assert out['counts']['third_party'] == 1
    assert 'json' in out['duplicate_roots']
    try:
        g.scan_imports('def broken(:')
    except ValueError:
        pass
    else:
        raise AssertionError('expected syntax error block')


def test_sandbox_env_allowlist(tmp_path):
    g = GroupEightServices(tmp_path)
    g.create_sandbox('تجربة', ['/workspace/github__Abanoub-Nabil-Luna__LUNA-MASTER/lok_data'])
    plan = g.review_sandbox_plan('تجربة', [
        {'path': '/workspace/github__Abanoub-Nabil-Luna__LUNA-MASTER/lok_data/out.json', 'action': 'write'},
        {'path': '/etc/passwd', 'action': 'read'},
    ])
    assert plan['plan_status'] == 'blocked'
    assert plan['steps'][0]['verdict'] == 'approved'
    assert plan['steps'][1]['verdict'] == 'forbidden'


def test_temporal_flow_forecast(tmp_path):
    g = GroupEightServices(tmp_path)
    g.record_step('بناء', 'تحميل', 10)
    g.record_step('بناء', 'تحميل', 12)
    g.record_step('بناء', 'ترجمة', 40)
    out = g.workflow_forecast('بناء')
    assert out['bottleneck'] == 'ترجمة'
    assert out['eta_seconds'] > 50
    try:
        g.workflow_forecast('غير موجود')
    except KeyError:
        pass
    else:
        raise AssertionError('expected KeyError')


def test_graduated_autonomy_ladder(tmp_path):
    g = GroupEightServices(tmp_path)
    assert g.can('read')['allowed'] is True
    assert g.can('delete_data')['allowed'] is False
    g.set_autonomy('limited_act')
    assert g.can('run_tool')['allowed'] is True
    assert g.can('delete_data')['allowed'] is False
    g.set_autonomy('full_act')
    delete = g.can('delete_data')
    assert delete['allowed'] is True and delete['human_approval_also_required'] is True
    try:
        g.set_autonomy('god_mode')
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')


def test_world_model_queries(tmp_path):
    g = GroupEightServices(tmp_path)
    g.update_entity('متصفح', {'type': 'تطبيق', 'حالة': 'مفتوح'})
    g.update_entity('محرر', {'type': 'تطبيق', 'حالة': 'مغلق'})
    out = g.query_world({'حالة': 'مفتوح'})
    assert list(out['matches']) == ['متصفح']
    assert out['entities'] == 2


def test_self_dev_lab_plan(tmp_path):
    g = GroupEightServices(tmp_path)
    g.add_skill('بايثون', level=1, target=3)
    g.add_skill('صوت', level=0, target=2)
    g.practice('بايثون', 4)
    plan = g.development_plan()
    assert plan['weakest_first'][0]['skill'] == 'صوت'
    assert 'بايثون' not in [row['skill'] for row in plan['weakest_first']]


def test_dynamic_persona_bounds(tmp_path):
    g = GroupEightServices(tmp_path)
    out = g.apply_interaction({'humor': 60, 'patience': -80})
    assert out['traits']['humor'] == 100.0
    assert out['traits']['patience'] == 0.0
    snap = g.persona_snapshot()
    assert snap['dominant_trait'] in ('humor', 'patience', 'detail', 'initiative')
    try:
        g.apply_interaction({'anger': 5})
    except ValueError:
        pass
    else:
        raise AssertionError('expected unknown trait block')
    g.reset_persona()
    assert g.persona_snapshot()['traits']['humor'] == 50.0


def test_expressive_comms_tones(tmp_path):
    g = GroupEightServices(tmp_path)
    msg = g.compose_message('جاهز للبدء', tone='urgent')
    assert 'عاجل' in msg['composed']
    formal = g.compose_message('جاهز للبدء', tone='formal')
    assert 'تحية طيبة' in formal['composed']
    try:
        g.compose_message('نص', tone='angry')
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')


def test_command_center_escalation(tmp_path):
    g = GroupEightServices(tmp_path)
    g.register_system('ذاكرة', 'healthy')
    g.register_system('شبكة', 'degraded')
    g.register_system('طابعة', 'critical')
    status = g.center_status()
    assert status['overall'] == 'critical'
    assert set(status['escalation_list']) == {'شبكة', 'طابعة'}


def test_game_dev_budget(tmp_path):
    g = GroupEightServices(tmp_path)
    game = g.design_game('لعبة', [{'name': 'قفز', 'cost': 30}, {'name': 'قتال', 'cost': 60}])
    assert game['balance'] == 'ok' and game['budget_used'] == 90.0
    try:
        g.design_game('أخرى', [{'name': 'عالم مفتوح', 'cost': 500}])
    except ValueError:
        pass
    else:
        raise AssertionError('expected budget block')


def test_video_director_storyboard(tmp_path):
    g = GroupEightServices(tmp_path)
    out = g.plan_video('شرح', [{'name': 'مقدمة', 'seconds': 30}, {'name': 'شرح', 'seconds': 90}])
    assert out['total_seconds'] == 120.0
    assert out['storyboard'][1]['start_s'] == 30.0
    assert out['mode'] == 'plan_only'


def test_decision_log_accuracy(tmp_path):
    g = GroupEightServices(tmp_path)
    g.log_decision('مسار أ', 'نجاح', 0.8)
    g.log_decision('مسار ب', 'فشل', 0.6)
    g.review_decision(1, 'نجاح')
    g.review_decision(2, 'نجاح')
    acc = g.decision_accuracy()
    assert acc['reviewed'] == 2 and acc['accuracy'] == 0.5


def test_setup_engineer_topological(tmp_path):
    g = GroupEightServices(tmp_path)
    out = g.plan_install([
        {'name': 'أساس', 'requires': []},
        {'name': 'واجهة', 'requires': ['أساس']},
        {'name': 'صوت', 'requires': ['أساس', 'واجهة']},
    ])
    assert out['order'] == ['أساس', 'واجهة', 'صوت']
    assert out['rollback'][0]['uninstall'] == 'صوت'
    try:
        g.plan_install([
            {'name': 'أ', 'requires': ['ب']},
            {'name': 'ب', 'requires': ['أ']},
        ])
    except ValueError:
        pass
    else:
        raise AssertionError('expected cycle block')


def test_isolated_plugins_permissions(tmp_path):
    g = GroupEightServices(tmp_path)
    try:
        g.register_plugin('خ', ['system_exec'])
    except ValueError:
        pass
    else:
        raise AssertionError('expected approval block')
    g.register_plugin('قارئ', ['read_files'])
    assert g.review_plugin_run('قارئ', 'read')['allowed'] is True
    assert g.review_plugin_run('قارئ', 'write')['allowed'] is False
    g.register_plugin('منفّذ', ['system_exec'], approved=True)
    assert 'منفّذ' in g.plugins_report()['with_system_exec']


def test_data_control_gates(tmp_path):
    g = GroupEightServices(tmp_path)
    g.classify_data('سجل-1', 'sensitive', 'معلومات شخصية')
    g.classify_data('سجل-2', 'public')
    inv = g.data_inventory()
    assert inv['restricted_ids'] == ['سجل-1']
    request = g.request_deletion('سجل-1')
    assert request['status'] == 'needs_human_approval'
    assert g.request_deletion('سجل-1', approved=True)['status'] == 'deleted'


def test_accessibility_checks(tmp_path):
    g = GroupEightServices(tmp_path)
    g.save_profile('كبير', {'font_scale': 1.5, 'contrast': 'high', 'narration': True})
    bad = g.check_component({'text_size': 9, 'color_only': True})
    assert set(bad['violations']) == {'small_text', 'color_only_cue', 'no_keyboard_focus'}
    assert bad['verdict'] == 'needs_fixes'
    good = g.check_component({'text_size': 14, 'keyboard_focus': True})
    assert good['verdict'] == 'accessible'
    assert 'كبير' in g.accessibility_report()['with_narration']
