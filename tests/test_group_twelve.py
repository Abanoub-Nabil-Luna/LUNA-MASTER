import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / 'modules' / 'core'))

from loky_group12 import FEATURES, GroupTwelveServices  # noqa: E402


def make_service(tmp_path):
    return GroupTwelveServices(tmp_path)


def test_no_conflict_with_existing_luna_capabilities():
    source = (REPO / 'modules' / 'core' / 'features' / 'loky_group12.py').read_text(encoding='utf-8')
    assert 'def plan_organize' not in source and 'def search_files' not in source
    assert 'shutil' not in source and '_EXT_SYNONYMS' not in source
    main_source = (REPO / 'main.py').read_text(encoding='utf-8')
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
    # مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    main_source += '\n' + (REPO / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    # دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    for _extracted_ui in ('study_menu', 'feature_centers', 'integrations_center', 'semantic_memory_page'):
        main_source += '\n' + (REPO / 'modules' / 'ui' / (_extracted_ui + '.py')).read_text(encoding='utf-8')
    assert 'GROUP_THREE.organize_files' in main_source
    assert "'search_user_files'," in main_source


def test_gates_and_rows(tmp_path):
    service = make_service(tmp_path)
    assert len(FEATURES) == 4
    assert [r['number'] for r in service.rows()] == [5, 27, 40, 44]
    assert all(r['enabled'] for r in service.rows())
    service.set_group_enabled(False)
    try:
        service.record_write('a.txt', 'new', 'old')
    except RuntimeError as exc:
        assert 'المجموعة الثانية عشرة' in str(exc)
    else:
        raise AssertionError('المفروض التراجع يتوقف مع إيقاف المجموعة')
    service.set_group_enabled(True)
    service.set_enabled('file_undo', False)
    try:
        service.record_write('a.txt', 'new', 'old')
    except RuntimeError:
        pass
    else:
        raise AssertionError('المفروض التراجع يتوقف مع إيقاف الميزة')


def test_undo_write_delete_and_move(tmp_path):
    service = make_service(tmp_path)
    service.record_write('notes.txt', 'جديد', 'قديم')
    service.record_delete('notes.txt', 'قديم')
    service.record_move('a.txt', 'b.txt')
    assert service._journal_pos == 3
    first = service.undo()
    assert first['undone'] and first['kind'] == 'move_back'
    second = service.undo()
    assert second['kind'] == 'restore_deleted' and second['entry']['old'] == 'قديم'
    third = service.undo()
    assert third['kind'] == 'write_old' and third['entry']['old'] == 'قديم'
    drained = service.undo()
    assert drained['undone'] is False
    again = service.redo()
    assert again['redone'] and again['kind'] == 'redo_write'


def test_undo_apply_restores_file_inside_root(tmp_path):
    service = make_service(tmp_path)
    base = tmp_path / 'work'
    base.mkdir()
    (base / 'doc.txt').write_text('النسخة الأولى', encoding='utf-8')
    service.record_write('doc.txt', 'النسخة الثانية', 'النسخة الأولى')
    result = service.undo(apply_in=base)
    assert result['applied'] is True
    assert (base / 'doc.txt').read_text(encoding='utf-8') == 'النسخة الأولى'


def test_undo_rejects_oversized_snapshot_and_empty_path(tmp_path):
    service = make_service(tmp_path)
    try:
        service.record_write('', 'x', 'y')
    except ValueError as exc:
        assert 'مسار الملف مطلوب' in str(exc)
    else:
        raise AssertionError('المفروض يرفض مسارًا فارغًا')
    try:
        service.record_delete('big.bin', 'x' * 200_001)
    except ValueError as exc:
        assert '200 ألف' in str(exc)
    else:
        raise AssertionError('المفروض يرفض اللقطة الأكبر من الحد')


def test_time_manager_orders_by_deadline_then_priority(tmp_path):
    service = make_service(tmp_path)
    service.add_task('كتابة تقرير', 120, priority=3, deadline_minutes=60)
    service.add_task('إصلاح عاجل', 50, priority=1, deadline_minutes=30)
    service.add_task('مراجعة بريد', 40, priority=2)
    plan = service.plan_day(capacity_minutes=300)
    names = [b['task'] for b in plan['schedule']]
    assert names[0] == 'إصلاح عاجل'
    assert names.count('كتابة تقرير') == 3
    assert plan['overload_minutes'] == 0
    assert plan['unscheduled'] == []
    assert plan['incomplete'] == []


def test_time_manager_overload_and_validation(tmp_path):
    service = make_service(tmp_path)
    service.add_task('مهمة ضخمة', 500, priority=1)
    plan = service.plan_day(capacity_minutes=240)
    assert plan['overload_minutes'] == 260.0
    assert plan['unscheduled'] == []
    assert plan['incomplete'] == ['مهمة ضخمة']
    assert plan['blocks'] == 4
    try:
        service.add_task('صفر', 0)
    except ValueError as exc:
        assert 'أكبر من صفر' in str(exc)
    else:
        raise AssertionError('المفروض يرفض تقديرًا صفريًا')
    try:
        service.add_task('أولوية غلط', 30, priority=9)
    except ValueError:
        pass
    else:
        raise AssertionError('المفروض يرفض أولوية خارج 1..3')


def test_diagnosis_ranks_causes_and_uses_findings(tmp_path):
    service = make_service(tmp_path)
    result = service.diagnose(['لا_صوت', 'انهيار'])
    top = result['causes'][0]
    assert top['cause'] in ('خلل_تعريف', 'جهاز_الصوت')
    confirmed = service.diagnose(['بطء'], findings={'ضغط_المعالج': True})
    assert confirmed['causes'][0]['cause'] == 'ضغط_المعالج'
    assert confirmed['causes'][0]['confirmed_by_finding'] is True
    denied = service.diagnose(['بطء'], findings={'ضغط_المعالج': False})
    scores = {c['cause']: c['score'] for c in denied['causes']}
    assert scores['ضغط_المعالج'] < scores['امتلاء_القرص']


def test_diagnosis_rejects_unknown_symptoms(tmp_path):
    service = make_service(tmp_path)
    try:
        service.diagnose(['عرض_غامق_جدا'])
    except ValueError as exc:
        assert 'أعراض غير معروفة' in str(exc)
    else:
        raise AssertionError('المفروض يرفض عرضًا غير معروف')
    assert 'بطء' in service.known_symptoms()


def test_risk_prediction_levels_and_time_to_threshold(tmp_path):
    service = make_service(tmp_path)
    for value in (40.0, 45.0, 50.0, 55.0):
        service.record_metric('cpu_temp', value, warning=70.0, critical=85.0)
    prediction = service.predict_risk('cpu_temp')
    assert prediction['level'] == 'ok'
    assert prediction['slope_per_sample'] > 0
    assert prediction['minutes_to_critical'] is not None
    service.record_metric('cpu_temp', 86.0, warning=70.0, critical=85.0)
    assert service.predict_risk('cpu_temp')['level'] == 'critical'


def test_risk_prediction_insufficient_data_and_validation(tmp_path):
    service = make_service(tmp_path)
    service.record_metric('disk', 80.0, warning=85.0, critical=95.0)
    report = service.risks_report()
    assert report[0]['level'] == 'insufficient_data'
    try:
        service.record_metric('bad', 10.0, warning=90.0, critical=80.0)
    except ValueError as exc:
        assert 'أعلى من حد التحذير' in str(exc)
    else:
        raise AssertionError('المفروض يرفض عتبات مقلوبة')
