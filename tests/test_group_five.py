import json

from loky_group5 import FEATURES, GroupFiveServices


def _sample(tmp_path):
    src = tmp_path / 'project'
    src.mkdir()
    (src / 'a.txt').write_text('alpha', encoding='utf-8')
    (src / 'b.txt').write_text('beta', encoding='utf-8')
    (src / 'dup.txt').write_text('alpha', encoding='utf-8')
    return src


def test_group_five_gates_persist_and_rows_match_features(tmp_path):
    g = GroupFiveServices(tmp_path)
    assert len(FEATURES) == 8 and len(g.rows()) == 8
    assert {row['number'] for row in g.rows()} == set(range(44, 52))
    g.set_enabled('smart_archive', False)
    data = json.loads((tmp_path / 'group_features.json').read_text(encoding='utf-8'))
    assert data['features']['smart_archive'] is False
    assert data['groups']['group5'] is True
    try:
        g.create_snapshot([tmp_path / 'x'])
    except RuntimeError:
        pass
    else:
        raise AssertionError('disabled feature must be blocked')
    g.set_group_enabled(False)
    assert g.enabled('smart_archive') is False
    g.set_group_enabled(True)
    g.set_enabled('smart_archive', True)
    assert g.enabled('smart_archive') is True


def test_risk_forecast_ranks_patterns_and_resources(tmp_path):
    g = GroupFiveServices(tmp_path)
    risks = g.forecast_risks(
        'TimeoutError: connection refused\nTimeoutError again\nMemoryError soon',
        resource_sample={'cpu_percent': 95, 'mem_percent': 90, 'disk_percent': 92},
    )
    labels = [r['risk'] for r in risks]
    assert {'network', 'memory', 'cpu', 'memory_pressure', 'disk_pressure'} <= set(labels)
    assert risks[0]['likelihood'] >= risks[-1]['likelihood']
    assert all(r['mitigation_ar'] for r in risks)


def test_activity_transitions_segment_by_app_and_state(tmp_path):
    g = GroupFiveServices(tmp_path)
    samples = [
        {'app': 'editor', 'cpu': 30, 'at': 't1'},
        {'app': 'editor', 'cpu': 20, 'at': 't2'},
        {'app': 'browser', 'cpu': 5, 'at': 't3'},
        {'app': 'browser', 'cpu': 4, 'at': 't4'},
    ]
    segments = g.activity_transitions(samples)
    assert len(segments) == 2
    assert segments[0]['app'] == 'editor' and segments[0]['state'] == 'active'
    assert segments[1]['app'] == 'browser' and segments[1]['state'] == 'idle'


def test_gesture_registry_validates_and_matches(tmp_path):
    g = GroupFiveServices(tmp_path)
    pattern = [{'x': 0.0, 'y': 0.0}, {'x': 0.1, 'y': 0.0}, {'x': 0.2, 'y': 0.1}]
    added = g.add_gesture('swipe', pattern, 'open_study')
    assert added['points'] == 3 and added['needs_device_capture'] is True
    try:
        g.add_gesture('swipe', pattern, 'other')
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate gesture must be rejected')
    try:
        g.add_gesture('tiny', [{'x': 1.0}], 'noop')
    except ValueError:
        pass
    else:
        raise AssertionError('too-short pattern must be rejected')
    matched = g.match_gesture([{'x': 0.01, 'y': 0.0}, {'x': 0.11, 'y': 0.0}, {'x': 0.21, 'y': 0.1}])
    assert matched and matched['gesture'] == 'swipe'
    assert g.remove_gesture('swipe') is True and g.list_gestures() == []


def test_smart_archive_dedups_verifies_and_restores(tmp_path):
    g = GroupFiveServices(tmp_path)
    src = _sample(tmp_path)
    snap = g.create_snapshot([src / 'a.txt', src / 'dup.txt', src / 'missing.txt'], label='demo')
    assert snap['files'] == 2 and snap['reused_chunks'] == 1
    assert len(g.list_snapshots()) == 1
    check = g.verify_snapshot(snap['snapshot'])
    assert check['ok'] is True and check['broken'] == []
    target = tmp_path / 'restored'
    restored = g.restore_snapshot(snap['snapshot'], target)
    assert restored['restored'] == 2
    assert (target / 'a.txt').read_text(encoding='utf-8') == 'alpha'
    (g.chunks_dir / json.loads(
        (g.archives_dir / snap['snapshot'] / 'manifest.json').read_text(encoding='utf-8')
    )['files'][0]['sha256']).write_text('corrupted', encoding='utf-8')
    broken_check = g.verify_snapshot(snap['snapshot'])
    assert broken_check['ok'] is False and broken_check['broken']


def test_expert_council_weighted_quorum_and_dissent(tmp_path):
    g = GroupFiveServices(tmp_path)
    g.register_expert('architect', weight=2.0)
    g.register_expert('security', weight=1.0)
    g.register_expert('ux', weight=1.0)
    result = g.deliberate('اختيار خطة النسخ الاحتياطي', [
        {'expert': 'architect', 'option': 'snapshot_hourly', 'score': 0.9},
        {'expert': 'security', 'option': 'snapshot_hourly', 'score': 0.8},
        {'expert': 'ux', 'option': 'snapshot_daily', 'score': 0.7},
    ])
    assert result['winner'] == 'snapshot_hourly'
    assert result['ranked'][0]['weighted_score'] > result['ranked'][1]['weighted_score']
    assert result['quorum'] is True
    assert result['dissent'] == ['ux']
    try:
        g.deliberate('بدون خبراء', [{'expert': 'ghost', 'option': 'x', 'score': 1.0}])
    except (RuntimeError, ValueError):
        pass
    else:
        raise AssertionError('invalid deliberation must fail')


def test_digital_twin_snapshot_and_diff(tmp_path):
    g = GroupFiveServices(tmp_path)
    src = _sample(tmp_path)
    before = g.snapshot_twin(src)
    (src / 'c.txt').write_text('gamma', encoding='utf-8')
    (src / 'a.txt').write_text('alpha2', encoding='utf-8')
    (src / 'b.txt').unlink()
    after = g.snapshot_twin(src)
    diff = GroupFiveServices.diff_twins(before, after)
    assert diff['added'] == ['c.txt']
    assert diff['removed'] == ['b.txt']
    assert diff['changed'] == ['a.txt']


def test_natural_file_search_filters_extension(tmp_path):
    g = GroupFiveServices(tmp_path)
    (tmp_path / 'lecture.pdf').write_text('lecture notes about databases', encoding='utf-8')
    (tmp_path / 'notes.txt').write_text('lecture about databases in arabic', encoding='utf-8')
    result = g.natural_file_search('lecture pdf', roots=[tmp_path])
    paths = [r['path'] for r in result['results']]
    assert any(p.endswith('lecture.pdf') for p in paths)
    assert all(not p.endswith('notes.txt') for p in paths)


def test_code_quality_guard_flags_eval_long_and_bare_except(tmp_path):
    g = GroupFiveServices(tmp_path)
    bad = tmp_path / 'bad.py'
    body = '\n'.join(f'    x = {i}' for i in range(85))
    bad.write_text(
        'def run():\n' + body + '\n    eval("1+1")\n    return x\n'
        'def handler():\n    try:\n        pass\n    except:\n        pass\n',
        encoding='utf-8',
    )
    clean = tmp_path / 'clean.py'
    clean.write_text('def ok():\n    """Docstring."""\n    return 1\n', encoding='utf-8')
    report = g.code_quality_report([bad, clean, tmp_path / 'notes.md'])
    assert report['scanned_files'] == 2
    rules = {f['rule'] for f in report['findings']}
    assert {'forbidden_eval', 'long_function', 'bare_except'} <= rules
    assert 'missing_docstring' in rules
    assert report['score'] < 100
