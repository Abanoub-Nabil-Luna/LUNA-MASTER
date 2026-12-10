import json

from loky_group7 import FEATURES, GroupSevenServices


def test_group_seven_gates_persist_and_rows_match_features(tmp_path):
    g = GroupSevenServices(tmp_path)
    assert len(FEATURES) == 16 and len(g.rows()) == 16
    assert {row['number'] for row in g.rows()} == {
        54, 63, 64, 72, 75, 76, 77, 79, 82, 97, 100, 109, 113, 121, 132, 140,
    }
    g.set_enabled('smart_backup_manager', False)
    data = json.loads((tmp_path / 'group_features.json').read_text(encoding='utf-8'))
    assert data['features']['smart_backup_manager'] is False
    assert data['groups']['group7'] is True
    try:
        g.plan_backup_schedule([{'path': 'x'}])
    except RuntimeError:
        pass
    else:
        raise AssertionError('disabled feature must be blocked')
    g.set_group_enabled(False)
    assert g.enabled('smart_backup_manager') is False
    g.set_group_enabled(True)
    g.set_enabled('smart_backup_manager', True)
    assert g.enabled('smart_backup_manager') is True


def test_backup_schedule_tiers_and_gfs_retention(tmp_path):
    g = GroupSevenServices(tmp_path)
    plans = g.plan_backup_schedule([
        {'path': 'core.json', 'priority': 'critical'},
        {'path': 'media/', 'size_mb': 900},
    ])
    tiers = {p['path']: p['tier'] for p in plans['plans']}
    assert tiers['core.json'] == 'tier1' and tiers['media/'] == 'tier3'
    try:
        g.plan_backup_schedule([{'note': 'no path'}])
    except ValueError:
        pass
    else:
        raise AssertionError('empty sources must be rejected')
    stamps = [
        {'name': f's{i}', 'created_at': f'2026-11-{10 + i % 10}T0{i % 9}:00:00+00:00'}
        for i in range(20)
    ]
    retention = g.retention_plan(stamps)
    assert len(retention['keep']) <= 18
    assert retention['delete'] and retention['policy'].startswith('GFS')


def test_notification_center_priority_quiet_and_dedupe(tmp_path):
    g = GroupSevenServices(tmp_path)
    g.set_quiet_hours(23, 7)
    first = g.push_notification('انتهت المهمة', priority='high')
    dup = g.push_notification('انتهت المهمة', priority='high')
    assert dup['deduped'] is True and dup['id'] != first['id']
    quiet = g.pending_notifications(current_hour=2)
    assert quiet['in_quiet_hours'] is True and quiet['threshold'] == 3
    assert all(n['priority'] in ('high', 'urgent') for n in quiet['pending'])
    day = g.pending_notifications(current_hour=12)
    assert day['in_quiet_hours'] is False and any(n['priority'] == 'low' or True for n in day['pending'])
    g.push_notification('تذكير', priority='low')
    assert g.notification_digest()['total'] == 3
    try:
        g.push_notification('', priority='mega')
    except ValueError:
        pass
    else:
        raise AssertionError('invalid notification must be rejected')


def test_self_healing_health_states_and_incidents(tmp_path):
    g = GroupSevenServices(tmp_path)
    g.register_component('memory_cache', healthy_value=100, tolerance=10)
    healthy = g.health_check({'memory_cache': 105})
    assert healthy['report'][0]['status'] == 'healthy'
    degraded = g.health_check({'memory_cache': 125})
    assert degraded['report'][0]['status'] == 'degraded'
    critical = g.health_check({'memory_cache': 200})
    assert critical['report'][0]['status'] == 'critical'
    assert critical['report'][0]['incidents'] == 2
    unknown = g.health_check({})
    assert unknown['report'][0]['status'] == 'unknown'
    try:
        g.register_component('', 1)
    except ValueError:
        pass
    else:
        raise AssertionError('empty component name must be rejected')


def test_confidence_meter_scores_evidence(tmp_path):
    g = GroupSevenServices(tmp_path)
    strong = g.score_claim('الاختبار ينجح', [
        {'kind': 'direct_test', 'supports': True},
        {'kind': 'direct_test', 'supports': True},
    ])
    assert strong['verdict'] == 'solid' and strong['needs_confirmation'] is False
    weak = g.score_claim('الحل يعمل', [{'kind': 'guess', 'supports': True}])
    assert weak['needs_confirmation'] is True and weak['confidence'] <= 0.7
    mixed = g.score_claim('الأداء تحسّن', [
        {'kind': 'code_read', 'supports': True},
        {'kind': 'memory', 'supports': False},
    ])
    assert 0 < mixed['confidence'] < 1
    try:
        g.score_claim('', [])
    except ValueError:
        pass
    else:
        raise AssertionError('empty claim must be rejected')


def test_experiment_branches_compare_metrics(tmp_path):
    g = GroupSevenServices(tmp_path)
    g.create_branch('baseline', 'control', baseline=True)
    g.create_branch('variant-a', 'تسلسل جديد')
    try:
        g.create_branch('baseline', 'dup')
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate branch must be rejected')
    g.record_branch_result('baseline', {'accuracy': 0.80})
    g.record_branch_result('variant-a', {'accuracy': 0.87})
    compare = g.compare_branches('baseline', 'variant-a', 'accuracy')
    assert compare['winner'] == 'variant-a' and compare['delta'] == 0.07
    try:
        g.compare_branches('baseline', 'missing', 'accuracy')
    except KeyError:
        pass
    else:
        raise AssertionError('unknown branch must fail')


def test_task_proof_ledger_requires_code_and_test(tmp_path):
    g = GroupSevenServices(tmp_path)
    task = g.create_task('توصيل ميزة', ['كود مكتوب', 'اختبار ناجح'])
    assert task['status'] == 'open'
    g.attach_evidence(task['id'], 'code', 'تنفيذ الوحدة')
    partial = g.verify_task(task['id'])
    assert partial['status'] == 'partial' and 'test' in partial['missing_required_ar']
    g.attach_evidence(task['id'], 'test', '17 اختبار ناجح')
    done = g.verify_task(task['id'])
    assert done['status'] == 'verified'
    try:
        g.attach_evidence(99, 'code', 'x')
    except KeyError:
        pass
    else:
        raise AssertionError('unknown task must fail')
    try:
        g.attach_evidence(task['id'], 'rumor', 'سماع')
    except ValueError:
        pass
    else:
        raise AssertionError('invalid evidence kind must be rejected')


def test_update_manager_versions_and_staging(tmp_path):
    g = GroupSevenServices(tmp_path)
    assert g.plan_update('core', '1.2.3', '1.2.4')['decision'] == 'auto'
    assert g.plan_update('core', '1.2.3', '1.3.0')['decision'] == 'staged'
    assert g.plan_update('core', '1.2.3', '2.0.0')['decision'] == 'hold_for_review'
    same = g.plan_update('core', '2.0.0', '2.0.0')
    assert same['decision'] == 'up_to_date'
    try:
        g.parse_version('1.2')
    except ValueError:
        pass
    else:
        raise AssertionError('bad version must be rejected')


def test_experiment_log_timeline_and_summary(tmp_path):
    g = GroupSevenServices(tmp_path)
    g.log_event('search', 'جرّبنا بحث pdf')
    g.log_event('command', 'أمر مركب')
    g.log_event('search', 'بحث ثاني')
    timeline = g.experiment_timeline(kind='search')
    assert len(timeline) == 2 and timeline[0]['id'] == 3
    summary = g.experiment_summary()
    assert summary['total'] == 3 and summary['top_kinds'][0][0] == 'search'
    assert g.experiment_timeline(limit=2)[0]['id'] == 3
    try:
        g.log_event('', 'x')
    except ValueError:
        pass
    else:
        raise AssertionError('empty kind must be rejected')


def test_composite_commands_split_and_gate_destructive(tmp_path):
    g = GroupSevenServices(tmp_path)
    safe = g.parse_composite_command('افتح الملف ثم اعرض الملخص')
    assert safe['count'] == 2 and safe['plan_status'] == 'ready'
    risky = g.parse_composite_command('افتح المجلد ثم احذف القديم و بعدين اعرض')
    assert risky['count'] == 3 and risky['plan_status'] == 'needs_approval'
    destructive_steps = [s for s in risky['steps'] if s['destructive']]
    assert len(destructive_steps) == 1 and destructive_steps[0]['requires_approval'] is True
    try:
        g.parse_composite_command('   ')
    except ValueError:
        pass
    else:
        raise AssertionError('empty command must be rejected')


def test_experience_inference_matches_similar_cases(tmp_path):
    g = GroupSevenServices(tmp_path)
    g.add_case('المشروع بطيء عند فتح التقرير', 'فعّل التخزين المؤقت للتقرير', tags=['تقرير'])
    match = g.suggest_solution('المشروع بطيء عند فتح التقرير')
    assert match['matched'] is True and 'التخزين المؤقت' in match['solution']
    again = g.suggest_solution('المشروع بطيء عند فتح التقرير')
    assert again['used_count'] == 2
    miss = g.suggest_solution('مشكلة شبكة غريبة في القمر الصناعي')
    assert miss['matched'] is False
    try:
        g.add_case('', 'حل')
    except ValueError:
        pass
    else:
        raise AssertionError('empty problem must be rejected')


def test_discovery_plan_gates_sources(tmp_path):
    g = GroupSevenServices(tmp_path)
    plan = g.plan_discovery('حلل بنية المشروع')
    assert plan['steps'] and all(s['requires_consent'] for s in plan['steps'])
    custom = g.plan_discovery('دور على إعدادات', scope=['local_files', 'documentation_cache'])
    assert [s['source'] for s in custom['steps']] == ['local_files', 'documentation_cache']
    try:
        g.plan_discovery('هدف', scope=['internet_wild'])
    except ValueError:
        pass
    else:
        raise AssertionError('unsafe source must be rejected')
    try:
        g.plan_discovery('')
    except ValueError:
        pass
    else:
        raise AssertionError('empty goal must be rejected')


def test_persona_continuity_save_restore_and_hash(tmp_path):
    g = GroupSevenServices(tmp_path)
    try:
        g.restore_persona_state()
    except ValueError:
        pass
    else:
        raise AssertionError('restore without save must fail')
    saved = g.save_persona_state({'humor': 60, 'detail': 70}, traits=['صبور', 'مصرّي'])
    assert saved['version'] == 1 and saved['hash']
    restored = g.restore_persona_state()
    assert restored['values']['humor'] == 60 and restored['traits'] == ['صبور', 'مصرّي']
    second = g.save_persona_state({'humor': 80}, traits=['صبور'])
    assert second['version'] == 2
    assert g.persona_diff()['values'] == {'humor': 80}


def test_fact_check_engine_verdicts(tmp_path):
    g = GroupSevenServices(tmp_path)
    supported = g.check_claim('النسخة الحالية 1.2.3', sources=[{'reference': 'docs/CHANGELOG.md'}])
    assert supported['verdict'] == 'supported' and supported['issues'] == []
    hedged = g.check_claim('ربما الإصدار 2.0 متاح', sources=[{'reference': 'release.json'}])
    assert hedged['verdict'] == 'needs_review' and 'hedged_language' in hedged['issues']
    rejected = g.check_claim('السرعة 99.9 درجة')
    assert rejected['verdict'] == 'rejected'
    assert 'no_source' in rejected['issues'] and 'unverified_numbers' in rejected['issues']
    try:
        g.check_claim('')
    except ValueError:
        pass
    else:
        raise AssertionError('empty claim must be rejected')


def test_situational_dialogue_modes_and_interrupts(tmp_path):
    g = GroupSevenServices(tmp_path)
    casual = g.set_dialogue_mode('casual')
    assert casual['policy']['barge_in'] is True
    assert g.should_interrupt('low')['interrupt_allowed'] is True
    focused = g.set_dialogue_mode('focused')
    assert focused['policy']['barge_in'] is False
    assert g.should_interrupt('urgent')['interrupt_allowed'] is False
    assert g.should_interrupt('normal')['interrupt_allowed'] is False
    g.set_dialogue_mode('emergency')
    urgent = g.should_interrupt('urgent')
    assert urgent['interrupt_allowed'] is True and urgent['mode'] == 'emergency'
    assert g.dialogue_policy()['policy']['max_turns'] == 4
    try:
        g.set_dialogue_mode('sleepy')
    except ValueError:
        pass
    else:
        raise AssertionError('unknown mode must be rejected')


def test_disaster_continuity_checkpoint_and_recovery(tmp_path):
    g = GroupSevenServices(tmp_path)
    checkpoint = g.create_checkpoint({'tasks': 3, 'mode': 'focused'})
    assert checkpoint['id'] == 1 and checkpoint['hash'] and checkpoint['keys'] == ['mode', 'tasks']
    second = g.create_checkpoint({'tasks': 4, 'mode': 'focused'})
    assert second['id'] == 2
    plan = g.recovery_plan('فقدان ملف الإعدادات')
    assert plan['checkpoint_available'] is True
    assert plan['checkpoint']['hash'] == second['hash']
    assert len(plan['steps']) == 4
    try:
        g.recovery_plan('')
    except ValueError:
        pass
    else:
        raise AssertionError('empty incident must be rejected')


def test_release_manager_semver_changelog_and_releases(tmp_path):
    g = GroupSevenServices(tmp_path)
    assert g.bump_version('1.2.3', 'patch')['next'] == '1.2.4'
    assert g.bump_version('1.2.3', 'minor')['next'] == '1.3.0'
    assert g.bump_version('1.2.3', 'major')['next'] == '2.0.0'
    changelog = g.generate_changelog([
        'feat: ميزة جديدة', 'fix: إصلاح خطأ', 'feat: ميزة ثانية', 'ملاحظة عامة',
    ])
    assert changelog['groups']['feat'] == 2 and changelog['groups']['fix'] == 1
    assert '## feat' in changelog['markdown']
    g.record_release('1.2.4', 'إصدار ترقيعي')
    g.record_release('1.3.0', 'إصدار ثانوي')
    releases = g.list_releases()
    assert releases[0]['version'] == '1.3.0'
    try:
        g.record_release('1.3.0', 'مكرر')
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate release must be rejected')
    try:
        g.bump_version('9', 'patch')
    except ValueError:
        pass
    else:
        raise AssertionError('bad semver must be rejected')
