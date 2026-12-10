# -*- coding: utf-8 -*-
"""اختبارات المجموعة التاسعة — نوى محلية صادقة لعشر ميزات مؤجلة."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / 'modules' / 'core')):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_group9 import GroupNineServices, FEATURES  # noqa: E402


def test_feature_identity_and_gates(tmp_path):
    assert len(FEATURES) == 10
    g = GroupNineServices(tmp_path)
    assert g.GROUP_KEY == 'group9' and len(g.rows()) == 10
    g.set_group_enabled(False)
    try:
        g.run_battery()
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected gate block')


def test_layered_thinking_gate(tmp_path):
    g = GroupNineServices(tmp_path)
    g.create_thinking_task('إصلاح خطأ', ['اقرأ السجل', 'جرّب إصلاحًا'])
    g.record_layer(1, 'plan', 'خطة أولية')
    assert g.review_gate(1)['gate'] == 'blocked'
    g.record_layer(1, 'execute', 'تم التعديل')
    assert g.review_gate(1)['gate'] == 'blocked'
    g.record_layer(1, 'execute', 'تم التعديل', evidence=['diff', 'اختبار ناجح'])
    g.record_layer(1, 'review', 'مراجعة تمت')
    assert g.review_gate(1)['gate'] == 'passed'
    try:
        g.record_layer(1, 'dream', 'x')
    except ValueError:
        pass
    else:
        raise AssertionError('expected unknown stage block')


def test_cognitive_awareness_calibration(tmp_path):
    g = GroupNineServices(tmp_path)
    out = g.declare_knowledge('تاريخ بايثون', 'known')
    assert out['calibrated'] == 'unsure' and out['downgraded'] is True
    known = g.declare_knowledge('بنية المشروع', 'known', evidence=['قرأت main.py'])
    assert known['calibrated'] == 'known' and known['downgraded'] is False
    report = g.self_report()
    assert report['by_level'].get('unsure') == 1 and 'تاريخ بايثون' in report['overclaims']
    try:
        g.declare_knowledge('م', 'omniscient')
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')


def test_implicit_context_flags(tmp_path):
    g = GroupNineServices(tmp_path)
    out = g.analyze_utterance('شغّله تاني...')
    assert 'unresolved_reference' in out['flags']
    assert 'ellipsis' in out['flags']
    assert out['confidence_cap'] == 0.5
    resolved = g.analyze_utterance('شغّله تاني', history=['المتصفح ده'])
    assert 'unresolved_reference' not in resolved['flags']
    assert resolved['confidence_cap'] == 0.9


def test_hypothesis_engine(tmp_path):
    g = GroupNineServices(tmp_path)
    out = g.generate_hypotheses('الأداء نزل بعد التحديث', x='التحديث', y='الأداء')
    assert len(out['hypotheses']) == 4
    kinds = {h['kind'] for h in out['hypotheses']}
    assert kinds == {'cause_effect', 'correlation', 'reverse', 'external'}
    g.record_hypothesis_test(1, True)
    g.record_hypothesis_test(2, False)
    report = g.hypotheses_report()
    assert report['supported'] == 1 and report['refuted'] == 1
    try:
        g.generate_hypotheses('', 'x', 'y')
    except ValueError:
        pass
    else:
        raise AssertionError('expected ValueError')


def test_knowledge_gaps(tmp_path):
    g = GroupNineServices(tmp_path)
    g.log_unanswered('إزاي أصلح الذاكرة؟')
    g.log_unanswered('إزاي أصلح الذاكرة؟')
    g.log_unanswered('سؤال تاني')
    report = g.gap_report()
    assert report['total_questions'] == 2 and report['open'] == 2
    assert report['top_gaps'][0] == 'إزاي أصلح الذاكرة؟'
    g.link_answer('سؤال تاني', 'docs/README.md')
    report = g.gap_report()
    assert report['answered'] == 1 and report['coverage'] == 0.5
    try:
        g.link_answer('إزاي أصلح الذاكرة؟', '')
    except ValueError:
        pass
    else:
        raise AssertionError('expected no-source block')


def test_knowledge_extraction_index_search(tmp_path):
    g = GroupNineServices(tmp_path)
    g.index_file('docs/a.md', 'التخزين المؤقت يحسّن الأداء كثيرًا في التقارير الكبيرة')
    g.index_file('docs/b.md', 'الشبكة تحتاج إعدادات خاصة للقمر الصناعي')
    out = g.search('التخزين المؤقت')
    assert out['matches'][0]['path'] == 'docs/a.md'
    assert out['status'] == 'local_index_only'
    assert g.search('كلمة غير موجودة')['matches'] == []
    try:
        g.index_file('empty.md', 'من في على')
    except ValueError:
        pass
    else:
        raise AssertionError('expected empty index block')


def test_intelligence_battery_local_only(tmp_path):
    g = GroupNineServices(tmp_path)
    out = g.run_battery()
    assert out['score'] == 1.0
    assert len(out['probes']) == 5
    assert all(p['passed'] for p in out['probes'])
    assert 'ليس مقياس LLM' in out['note_ar']


def test_long_horizon_mission(tmp_path):
    g = GroupNineServices(tmp_path)
    g.start_mission('هجرة قاعدة', ['نسخ احتياطي', 'تحويل', 'تحقق'])
    try:
        g.checkpoint(1, 0, [])
    except ValueError:
        pass
    else:
        raise AssertionError('expected no-artifacts block')
    g.checkpoint(1, 0, ['backup.tar'])
    report = g.mission_report(1)
    assert report['completed'] == 1 and report['total'] == 3
    assert 'تحويل' in report['resume_plan']
    g.checkpoint(1, 1, ['converted.db'])
    g.checkpoint(1, 2, ['verified.log'])
    assert g.mission_report(1)['resume_plan'] == 'اكتملت'
    try:
        g.checkpoint(1, 9, ['x'])
    except ValueError:
        pass
    else:
        raise AssertionError('expected range block')


def test_skills_assessment_calibration(tmp_path):
    g = GroupNineServices(tmp_path)
    out = g.assess([
        {'skill': 'بحث محلي', 'claimed_level': 4, 'demonstrated_level': 4},
        {'skill': 'رؤية', 'claimed_level': 5, 'demonstrated_level': None},
        {'skill': 'صوت', 'claimed_level': 3, 'demonstrated_level': 1},
    ])
    verdicts = {r['skill']: r['verdict'] for r in out['results']}
    assert verdicts['بحث محلي'] == 'calibrated'
    assert verdicts['رؤية'] == 'unverified'
    assert verdicts['صوت'] == 'overclaimed'
    assert 'صوت' in out['weak_skills']


def test_task_execution_retries_and_compensation(tmp_path):
    g = GroupNineServices(tmp_path)
    g.submit_task('ترحيل', ['خطوة أولى', 'خطوة تانية'], max_retries=2)
    out = g.advance(1, 'success')
    assert out['cursor'] == 1 and out['status'] == 'running'
    for _ in range(3):
        out = g.advance(1, 'failure')
    assert out['status'] == 'failed_compensated'
    assert out['retries'] == 3
    try:
        g.advance(1, 'success')
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected finished-task block')
    g.submit_task('سريعة', ['وحيدة'])
    done = g.advance(2, 'success')
    assert done['status'] == 'completed'
    g.submit_task('تالتة', ['خطوة'])
    try:
        g.advance(3, 'maybe')
    except ValueError:
        pass
    else:
        raise AssertionError('expected outcome block')
    try:
        g.advance(2, 'success')
    except RuntimeError:
        pass
    else:
        raise AssertionError('expected finished-task block')
