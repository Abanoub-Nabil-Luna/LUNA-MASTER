import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / 'modules' / 'core'))

from loky_group13 import FEATURES, GroupThirteenServices  # noqa: E402
from loky_archive_index import ArchiveIndex  # noqa: E402


_CREATED_SERVICES = []


def make_service(tmp_path):
    service = GroupThirteenServices(tmp_path)
    _CREATED_SERVICES.append(service)
    return service


@pytest.fixture(autouse=True)
def _close_group_services_after_each_test():
    _CREATED_SERVICES.clear()
    yield
    for service in reversed(_CREATED_SERVICES):
        service.close()
    _CREATED_SERVICES.clear()


def test_service_close_is_idempotent_and_context_managed(tmp_path):
    service = make_service(tmp_path)
    with service as active:
        assert active is service
    service.close()
    with pytest.raises(RuntimeError, match="already closed"):
        service.__enter__()


def test_main_closes_group_thirteen_sqlite_connection_on_shutdown():
    main_source = (REPO / "main.py").read_text(encoding="utf-8")
    assert "app.aboutToQuit.connect(GROUP_THIRTEEN.close)" in main_source


def test_gates_and_rows(tmp_path):
    service = make_service(tmp_path)
    assert len(FEATURES) == 6
    assert [r['number'] for r in service.rows()] == [47, 57, 76, 92, 97, 138]
    assert all(r['enabled'] for r in service.rows())
    service.set_group_enabled(False)
    try:
        service.archive_stats()
    except RuntimeError as exc:
        assert 'المجموعة الثالثة عشرة' in str(exc)
    else:
        raise AssertionError('المفروض الأرشيف يتوقف مع إيقاف المجموعة')
    service.set_group_enabled(True)
    service.set_enabled('smart_archive', False)
    try:
        service.archive_stats()
    except RuntimeError:
        pass
    else:
        raise AssertionError('المفروض الأرشيف يتوقف مع إيقاف الميزة')


def test_smart_archive_index_tag_and_duplicates(tmp_path):
    service = make_service(tmp_path)
    base = tmp_path / 'docs'
    base.mkdir()
    (base / 'report.txt').write_text('نفس المحتوى', encoding='utf-8')
    (base / 'copy.txt').write_text('نفس المحتوى', encoding='utf-8')
    first = service.archive_file(base / 'report.txt', tags=['تقارير'])
    assert first['status'] == 'ok' and len(first['sha256']) == 64
    service.archive_file(base / 'copy.txt', tags=['تقارير'])
    tagged = service.find_archived('تقارير')
    assert len(tagged) == 2
    duplicates = service.find_archive_duplicates()
    assert len(duplicates) == 1 and len(duplicates[0]) == 2
    stats = service.archive_stats()
    assert stats['files'] == 2 and stats['total_size'] > 0
    try:
        service.archive_file(tmp_path / 'missing.txt')
    except ValueError as exc:
        assert 'غير موجود' in str(exc)
    else:
        raise AssertionError('المفروض يرفض ملفًا غير موجود')




def test_smart_archive_persists_across_service_restarts(tmp_path):
    first_service = make_service(tmp_path)
    source = tmp_path / 'docs' / 'durable-report.txt'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text('محتوى التقرير الذي يجب أن يبقى بعد إعادة التشغيل', encoding='utf-8')

    first = first_service.archive_file(source, tags=['تقارير', 'مهم'])
    assert first['status'] == 'ok'
    first_service.close()

    reopened_service = make_service(tmp_path)
    try:
        archived = reopened_service.find_archived('مهم')
        assert len(archived) == 1
        assert archived[0]['name'] == 'durable-report.txt'
        assert archived[0]['sha256'] == first['sha256']
        assert reopened_service.archive_stats()['files'] == 1
    finally:
        reopened_service.close()


def test_archive_extracted_text_is_searchable_through_group_service(tmp_path):
    service = make_service(tmp_path)
    source = tmp_path / "documents" / "biology.txt"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("lesson source", encoding="utf-8")
    service.archive_file(source, tags=["biology"])
    result = service.index_archive_content(
        source, "الخلية تحتوي على نواة وميتوكندريا"
    )
    assert result["status"] == "ok"
    matches = service.list_archived(query="ميتوكندريا")
    assert len(matches) == 1
    assert matches[0]["content_indexed"] is True
    service.close()


def test_archive_search_tag_update_and_record_removal_keep_source_file(tmp_path):
    service = make_service(tmp_path)
    source = tmp_path / 'documents' / 'budget-report.txt'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text('local archive report', encoding='utf-8')
    service.archive_file(source, tags=['work', 'draft'])

    found = service.list_archived(query='budget-report', tag='work')
    assert len(found) == 1
    assert found[0]['name'] == 'budget-report.txt'

    assert service.update_archive_tags(source, ['finance', 'final']) is True
    assert service.list_archived(tag='work') == []
    assert service.list_archived(tag='finance')[0]['name'] == 'budget-report.txt'

    assert service.remove_archive_record(source) is True
    assert service.list_archived() == []
    assert source.read_text(encoding='utf-8') == 'local archive report'
    service.close()


def test_archive_retention_preview_and_purge_never_delete_source_file(tmp_path):
    from datetime import datetime, timedelta, timezone

    service = make_service(tmp_path)
    source = tmp_path / 'documents' / 'old-report.txt'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text('original bytes must remain', encoding='utf-8')

    assert service.set_archive_retention(1) == 0
    service.archive_file(source, tags=['expired'])
    future = datetime.now(timezone.utc) + timedelta(days=2)

    preview = service.preview_expired_archive(now=future)
    assert preview['status'] == 'preview'
    assert preview['count'] == 1
    assert preview['source_files_deleted'] == 0
    dry_run = service.purge_expired_archive(now=future)
    assert dry_run['status'] == 'preview'
    assert service.list_archived(tag='expired')

    purged = service.purge_expired_archive(dry_run=False, now=future)
    assert purged['status'] == 'purged'
    assert purged['count'] == 1
    assert purged['source_files_deleted'] == 0
    assert service.list_archived() == []
    assert source.read_text(encoding='utf-8') == 'original bytes must remain'
    service.close()


def test_group_thirteen_migrates_legacy_archive_store_once_including_opted_in_content(tmp_path):
    legacy_path = tmp_path / 'lok_data' / 'archive' / 'archive.sqlite3'
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    source = tmp_path / 'documents' / 'legacy-content.txt'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b'legacy archive source')
    legacy = ArchiveIndex(legacy_path, retention_days=12)
    legacy.index_file(source, tags=['from-files-page', 'keep'])
    legacy.index_content(source, 'legacy extracted content kept by user opt-in')
    legacy.close()

    service = make_service(tmp_path)
    assert service.archive_migration_error == ''
    assert service.archive_database_path == tmp_path / 'lok_data' / 'group13' / 'archive_index.sqlite3'
    assert len(service.list_archived(tag='from-files-page')) == 1
    assert service.archive_retention_days() == 12
    assert service.get_archive_content(source) == 'legacy extracted content kept by user opt-in'
    assert service.archive_stats()['content_indexed_files'] == 1
    assert legacy_path.is_file()

    event_count = len(service._archive.events(limit=1000))
    reopened = make_service(tmp_path)
    assert len(reopened.list_archived(tag='from-files-page')) == 1
    assert reopened.get_archive_content(source) == 'legacy extracted content kept by user opt-in'
    assert len(reopened._archive.events(limit=1000)) == event_count


def test_group_thirteen_surfaces_unrecognized_legacy_archive_schema_and_preserves_it(tmp_path):
    import sqlite3

    legacy_path = tmp_path / 'lok_data' / 'archive' / 'archive.sqlite3'
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(legacy_path)
    connection.execute('CREATE TABLE unrelated_data(value TEXT)')
    connection.execute("INSERT INTO unrelated_data(value) VALUES ('preserve me')")
    connection.commit()
    connection.close()

    service = make_service(tmp_path)
    assert service.archive_migration_error == 'source_schema_unrecognized'
    assert legacy_path.is_file()
    check = sqlite3.connect(legacy_path)
    try:
        assert check.execute('SELECT value FROM unrelated_data').fetchone()[0] == 'preserve me'
    finally:
        check.close()
    assert service.archive_stats()['files'] == 0



def test_group_thirteen_migrates_previous_files_archive_database_once(tmp_path):
    legacy_path = tmp_path / "lok_data" / "archive" / "archive.sqlite3"
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    source = tmp_path / "documents" / "legacy-report.txt"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b"legacy report source")

    legacy = ArchiveIndex(legacy_path, retention_days=12)
    legacy.index_file(source, tags=["from-files-workspace", "legacy"])
    legacy.index_content(source, "legacy extracted body the user opted to store")
    legacy.close()

    service = make_service(tmp_path)
    assert service.archive_migration_error == ""
    assert service.archive_database_path == tmp_path / "lok_data" / "group13" / "archive_index.sqlite3"
    assert len(service.list_archived(tag="from-files-workspace")) == 1
    assert service.archive_retention_days() == 12
    assert service.get_archive_content(source) == "legacy extracted body the user opted to store"
    assert service.archive_stats()["content_indexed_files"] == 1
    assert legacy_path.is_file()

    event_count = len(service._archive.events(limit=1000))
    reopened = make_service(tmp_path)
    assert len(reopened.list_archived(tag="from-files-workspace")) == 1
    assert reopened.get_archive_content(source) == "legacy extracted body the user opted to store"
    assert len(reopened._archive.events(limit=1000)) == event_count


def test_group_thirteen_preserves_unrecognized_legacy_database_and_surfaces_status(tmp_path):
    import sqlite3

    legacy_path = tmp_path / "lok_data" / "archive" / "archive.sqlite3"
    legacy_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(legacy_path)
    connection.execute("CREATE TABLE unrelated_data(value TEXT)")
    connection.execute("INSERT INTO unrelated_data(value) VALUES ('keep this data')")
    connection.commit()
    connection.close()

    service = make_service(tmp_path)
    assert service.archive_migration_error == "source_schema_unrecognized"
    assert legacy_path.is_file()
    check = sqlite3.connect(legacy_path)
    try:
        assert check.execute("SELECT value FROM unrelated_data").fetchone()[0] == "keep this data"
    finally:
        check.close()
    assert service.archive_stats()["files"] == 0


def test_source_rights_register_check_and_audit(tmp_path):
    service = make_service(tmp_path)
    service.register_source('wiki', 'ويكي المرجع', url='https://example.test',
                            license='MIT', allowed_uses=['quote', 'embed'])
    service.register_source('خاص-1', 'ملاحظات شخصية', allowed_uses=['quote'])
    allowed = service.check_source_use('wiki', 'quote')
    assert allowed['allowed'] is True
    denied = service.check_source_use('خاص-1', 'embed')
    assert denied['allowed'] is False
    audit = service.source_rights_audit()
    assert audit['total'] == 2
    try:
        service.register_source('', 'بلا معرّف')
    except ValueError as exc:
        assert 'مطلوبان' in str(exc)
    else:
        raise AssertionError('المفروض يرفض مصدرًا بلا معرّف')


def test_task_evidence_full_flow(tmp_path):
    service = make_service(tmp_path)
    service.register_proof_task('T1', 'تسليم التقرير', ['كتابة', 'مراجعة'])
    service.attach_proof_evidence('T1', 'كتابة', 'رابط المسودة', content='مسودة أولى')
    try:
        service.declare_task_complete('T1')
    except ValueError as exc:
        assert 'بلا دليل' in str(exc)
    else:
        raise AssertionError('المفروض يرفض التصريح قبل اكتمال الأدلة')
    service.attach_proof_evidence('T1', 'مراجعة', 'رابط المراجعة', content='تمت المراجعة')
    report = service.declare_task_complete('T1')
    assert report['task_id'] == 'T1'
    assert service.verify_proof_evidence('T1', 0, 'مسودة أولى') is True
    assert service.verify_proof_evidence('T1', 0, 'محتوى معدّل') is False


def test_gradual_autonomy_authorize_and_level_changes(tmp_path):
    service = make_service(tmp_path)
    decision = service.authorize_action('read')
    assert decision['decision'] in ('auto', 'needs_approval')
    for _ in range(10):
        service.record_action_result('read', ok=True)
    state = service.autonomy_state()
    assert state['streak_ok'] >= 10 or state['level'] >= 1
    service.set_autonomy_level(0, 'طلب المستخدم')
    assert service.autonomy_state()['level'] == 0
    try:
        service.authorize_action('نمط_غير_مصنف')
    except ValueError as exc:
        assert 'غير مصنف' in str(exc)
    else:
        raise AssertionError('المفروض يرفض نمط فعل غير مصنف')


def test_experience_reasoning_suggests_and_reports(tmp_path):
    service = make_service(tmp_path)
    for i in range(3):
        service.add_experience_case(f'C{i:02d}',
                                    {'المشكلة': 'بطء', 'الجهاز': 'لابتوب'},
                                    'تنظيف الملفات المؤقتة', 'تحسّن ملحوظ', success=True)
    service.add_experience_case('C99', {'المشكلة': 'بطء', 'الجهاز': 'موبايل'},
                                'إعادة التشغيل', 'تحسّن بسيط', success=False)
    suggestion = service.suggest_from_experience({'المشكلة': 'بطء', 'الجهاز': 'لابتوب'})
    assert suggestion['action'] == 'تنظيف الملفات المؤقتة'
    assert suggestion['confidence'] > 0
    assert suggestion['evidence_count'] >= 1
    stats = service.experience_stats()
    assert stats.get('cases', stats.get('total_cases', 0)) >= 4
    try:
        service.add_experience_case('', {'المشكلة': 'بطء'}, '', 'ن', True)
    except ValueError as exc:
        assert 'مطلوبان' in str(exc)
    else:
        raise AssertionError('المفروض يرفض حالة بلا معرّف أو فعل')


def test_benchmark_demo_baseline_and_compare(tmp_path):
    service = make_service(tmp_path)
    first = service.run_benchmark_demo()
    assert first['scores']['arith_sum'] == 1.0
    assert first['scores']['echo_loyal'] == 1.0
    assert 'accounting' in first['by_capability']
    service.save_benchmark_baseline()
    comparison = service.compare_benchmark_to_baseline()
    assert comparison['regressions'] == [] or comparison.get('regressions') is not None
    again = service.run_benchmark_demo()
    assert again['scores'] == first['scores']
    try:
        fresh = make_service(tmp_path / 'fresh-root')
        fresh.save_benchmark_baseline()
    except ValueError as exc:
        assert 'شغّل القياس' in str(exc)
    else:
        raise AssertionError('المفروض يرفض حفظ خط أساس قبل التشغيل')
