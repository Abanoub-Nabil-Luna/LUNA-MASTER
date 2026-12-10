# -*- coding: utf-8 -*-
"""اختبارات المجموعة العاشرة — نوى محلية صادقة لستّ عشرة ميزة مؤجلة."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / 'modules' / 'core')):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_group10 import GroupTenServices, FEATURES  # noqa: E402


def test_feature_identity_and_gates(tmp_path):
    assert len(FEATURES) == 16
    g = GroupTenServices(tmp_path)
    assert g.GROUP_KEY == 'group10' and len(g.rows()) == 16
    g.set_group_enabled(False)
    try:
        g.create_flow('تجربة')
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected gate block')


def test_automation_builder_valid_and_cycle(tmp_path):
    g = GroupTenServices(tmp_path)
    g.create_flow('تنظيف يومي')
    g.add_node(1, 'start', 'trigger')
    g.add_node(1, 'clean', 'action')
    g.add_node(1, 'ask', 'condition')
    g.connect(1, 'start', 'clean')
    g.connect(1, 'clean', 'ask')
    check = g.validate_flow(1)
    assert check['valid'] is True
    try:
        g.connect(1, 'ask', 'start')
    except ValueError:
        pass
    else:
        raise AssertionError('expected cycle rejection')
    plan = g.export_plan(1)
    assert plan['mode'] == 'plan_only' and plan['steps'][0]['node'] == 'start'


def test_automation_builder_orphan_issue(tmp_path):
    g = GroupTenServices(tmp_path)
    g.create_flow('ناقص')
    g.add_node(1, 'start', 'trigger')
    g.add_node(1, 'lonely', 'action')
    check = g.validate_flow(1)
    assert check['valid'] is False and any('lonely' in i for i in check['issues'])


def test_session_recorder_review_and_replay(tmp_path):
    g = GroupTenServices(tmp_path)
    g.start_session('فتح برنامج')
    g.record_action(1, 'click', 'أيقونة', 0.5)
    g.record_action(1, 'wait', 'تحميل', 0.1)
    g.record_action(1, 'type', 'اسم', 0.1)
    review = g.review_session(1)
    assert review['actions'] == 3 and review['rapid_flags'] == 2
    plan = g.replay_plan(1, speed=2.0)
    assert plan['mode'] == 'plan_only' and plan['steps'][0]['delay_s'] == 0.25
    try:
        g.record_action(1, 'shutdown', 'نظام')
    except ValueError:
        pass
    else:
        raise AssertionError('expected invalid action rejection')


def test_window_planner_bounds(tmp_path):
    g = GroupTenServices(tmp_path)
    g.declare_screen('الرئيسية', 1920, 1080)
    ok = g.plan_window_action('المتصفح', 'move', 'الرئيسية', x=100, y=100, w=800, h=600)
    assert ok['mode'] == 'plan_only'
    try:
        g.plan_window_action('المتصفح', 'move', 'الرئيسية', x=1500, y=900, w=800, h=600)
    except ValueError:
        pass
    else:
        raise AssertionError('expected out-of-bounds rejection')
    try:
        g.plan_window_action('المتصفح', 'move', 'شاشة وهمية')
    except KeyError:
        pass
    else:
        raise AssertionError('expected unknown screen rejection')


def test_monitor_awareness_single_primary(tmp_path):
    g = GroupTenServices(tmp_path)
    g.register_monitor('أ', 1920, 1080, primary=True)
    try:
        g.register_monitor('ب', 1280, 720, primary=True)
    except ValueError:
        pass
    else:
        raise AssertionError('expected duplicate primary rejection')
    g.register_monitor('ب', 1280, 720)
    g.place_window('الذاكرة', 'أ', 10, 10, 400, 300)
    report = g.layout_report()
    assert report['total_windows'] == 1 and report['monitors']['أ']['primary'] is True
    try:
        g.place_window('كبير', 'ب', 0, 0, 9999, 100)
    except ValueError:
        pass
    else:
        raise AssertionError('expected bounds rejection')


def test_ui_generator_and_preview(tmp_path):
    g = GroupTenServices(tmp_path)
    ui = g.generate_ui('استبيان سريع', [
        {'kind': 'text_input', 'label': 'الاسم'},
        {'kind': 'dropdown', 'label': 'اللغة', 'options': ['عربي', 'إنجليزي']},
        {'kind': 'slider', 'label': 'التقييم', 'min': 1, 'max': 5},
    ])
    assert ui['mode'] == 'spec_only' and len(ui['widgets']) == 3
    preview = g.ui_preview(ui['id'])
    assert 'عربي / إنجليزي' in preview['preview']
    try:
        g.generate_ui('ناقص', [{'kind': 'dropdown', 'label': 'فارغة'}])
    except ValueError:
        pass
    else:
        raise AssertionError('expected empty dropdown rejection')


def test_local_collab_conflict_plan(tmp_path):
    g = GroupTenServices(tmp_path)
    g.register_device('لابتوب')
    g.register_device('مكتبي')
    g.stage_changes('لابتوب', [{'path': 'notes/a.md', 'op': 'edit'}])
    g.stage_changes('مكتبي', [{'path': 'notes/a.md', 'op': 'edit'},
                              {'path': 'notes/b.md', 'op': 'add'}])
    plan = g.sync_plan()
    assert len(plan['auto']) == 1 and len(plan['needs_human']) == 1
    assert plan['mode'] == 'plan_only'


def test_sensor_fusion_weighted(tmp_path):
    g = GroupTenServices(tmp_path)
    g.register_sensor('مايك', 'audio', weight=2.0)
    g.register_sensor('كاميرا', 'vision', weight=1.0)
    g.submit_reading('مايك', 10.0, 0.9)
    g.submit_reading('كاميرا', 10.2, 0.8)
    fused = g.fuse('audio')
    assert fused['status'] == 'consistent' and fused['inputs'] == ['مايك']
    try:
        g.register_sensor('وهمي', 'sixth_sense')
    except ValueError:
        pass
    else:
        raise AssertionError('expected invalid modality rejection')


def test_audio_studio_overlap(tmp_path):
    g = GroupTenServices(tmp_path)
    g.create_audio_project('بودكاست', 44100)
    g.add_clip(1, 1, 'مقدمة', 0.0, 10.0)
    try:
        g.add_clip(1, 1, 'متداخل', 5.0, 10.0)
    except ValueError:
        pass
    else:
        raise AssertionError('expected overlap rejection')
    g.add_clip(1, 2, 'موسيقى', 5.0, 10.0)
    plan = g.edit_plan(1)
    assert plan['timeline_s'] == 15.0 and plan['mode'] == 'plan_only'


def test_pronunciation_wer_cer(tmp_path):
    g = GroupTenServices(tmp_path)
    result = g.score_pronunciation('لونا مساعدة ذكية', 'لونا مساعدة ذكيا')
    assert result['wer'] == 0.3333 and result['cer'] > 0
    assert result['score'] == 0.6667
    report = g.pronunciation_report()
    assert report['samples'] == 1 and report['best_score'] == 0.6667
    try:
        g.score_pronunciation('', 'شيء')
    except ValueError:
        pass
    else:
        raise AssertionError('expected empty reference rejection')


def test_tts_planner_segments(tmp_path):
    g = GroupTenServices(tmp_path)
    plan = g.plan_narration('شرح', 'جملة أولى هنا. وجملة ثانية أطول قليلًا!', tone='formal')
    assert len(plan['segments']) == 2
    assert plan['segments'][1]['start_s'] == plan['segments'][0]['duration_s']
    assert plan['mode'] == 'plan_only'
    try:
        g.plan_narration('فارغ', '   ')
    except ValueError:
        pass
    else:
        raise AssertionError('expected empty script rejection')


def test_effects_lab_ranges(tmp_path):
    g = GroupTenServices(tmp_path)
    chain = g.design_chain('صوت هادئ', [
        {'kind': 'gain', 'gain_db': -6.0},
        {'kind': 'reverb', 'mix_pct': 30.0},
    ])
    assert len(chain['effects']) == 2
    try:
        g.design_chain('خارج المدى', [{'kind': 'gain', 'gain_db': 99.0}])
    except ValueError:
        pass
    else:
        raise AssertionError('expected range rejection')
    try:
        g.design_chain('غير مدعوم', [{'kind': 'autotune'}])
    except ValueError:
        pass
    else:
        raise AssertionError('expected unknown kind rejection')
    report = g.effects_report()
    assert report['chains'] == 1 and report['mode'] == 'plan_only'


def test_forensics_timeline_and_hash(tmp_path):
    g = GroupTenServices(tmp_path)
    g.import_events([
        {'ts': '2026-12-10T10:00:00', 'source': 'shell', 'kind': 'login'},
        {'ts': '2026-12-10T09:00:00', 'source': 'shell', 'kind': 'boot'},
        {'ts': '2026-12-10T10:00:00', 'source': 'shell', 'kind': 'exec'},
        {'ts': '2026-12-10T10:00:00', 'source': 'shell', 'kind': 'exec'},
    ])
    tl = g.timeline()
    assert tl['count'] == 4 and tl['events'][0]['kind'] == 'boot'
    flagged = g.flag_anomalies()
    assert flagged['count'] == 1 and flagged['anomalies'][0]['count'] == 3
    target = tmp_path / 'evidence.log'
    target.write_text('boot;login;exec', encoding='utf-8')
    h = g.hash_file(str(target))
    assert len(h['sha256']) == 64 and h['size_bytes'] > 0
    try:
        g.hash_file('/etc/passwd')
    except ValueError:
        pass
    else:
        raise AssertionError('expected outside-root rejection')


def test_digital_life_cleanup(tmp_path):
    g = GroupTenServices(tmp_path)
    g.record_item('cache/temp', 'cache', 512.0, 90)
    g.record_item('docs/report.pdf', 'file', 12.0, 60)
    g.record_item('docs/daily.md', 'file', 1.0, 2)
    plan = g.cleanup_plan(days_unused=30)
    assert plan['archive'] == ['docs/report.pdf']
    assert plan['delete_with_human_approval'] == ['cache/temp']
    report = g.life_report()
    assert report['items'] == 3 and report['total_mb'] == 525.0


def test_project_portfolio(tmp_path):
    g = GroupTenServices(tmp_path)
    g.create_project('تقرير شهري', 'تسليم تقرير ديسمبر')
    g.add_task(1, 'جمع البيانات', 'high')
    g.add_task(1, 'مراجعة لغوية', 'low')
    g.complete_task(1, 1)
    report = g.portfolio_report()
    entry = report['projects'][0]
    assert entry['progress'] == 0.5 and entry['next_actions'] == ['مراجعة لغوية']
    try:
        g.complete_task(1, 1)
    except ValueError:
        pass
    else:
        raise AssertionError('expected duplicate completion rejection')


def test_plugin_lab_manifest_and_plan(tmp_path):
    g = GroupTenServices(tmp_path)
    check = g.validate_manifest({'name': 'قارئ', 'version': '1.2.3', 'permissions': ['read_files']})
    assert check['valid'] is True
    try:
        g.validate_manifest({'name': 'شرير', 'version': '1.0', 'permissions': ['read_files']})
    except ValueError:
        pass
    else:
        raise AssertionError('expected bad semver rejection')
    try:
        g.validate_manifest({'name': 'شرير', 'version': '1.0.0', 'permissions': ['root_access']})
    except ValueError:
        pass
    else:
        raise AssertionError('expected unknown permission rejection')
    scaffold = g.scaffold('قارئ', ['read_files'])
    assert 'manifest.json' in scaffold['files']
    plan = g.safe_load_plan({'name': 'قارئ', 'version': '0.1.0', 'permissions': ['read_files']})
    assert plan['mode'] == 'plan_only' and plan['steps'][-1]['action'] == 'human_review_gate'


def test_workspace_notes(tmp_path):
    g = GroupTenServices(tmp_path)
    g.create_space('العمل', ['أبوناوب', 'لونا'])
    g.post_note(1, 'لونا', 'جاهزة للبدء')
    summary = g.space_summary(1)
    assert summary['notes'] == 1 and summary['by_author'] == {'لونا': 1}
    try:
        g.post_note(1, 'غريب', 'مرحبا')
    except KeyError:
        pass
    else:
        raise AssertionError('expected non-member rejection')
    try:
        g.post_note(1, 'لونا', '  ')
    except ValueError:
        pass
    else:
        raise AssertionError('expected empty note rejection')
