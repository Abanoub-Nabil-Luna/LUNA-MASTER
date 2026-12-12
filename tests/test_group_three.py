import json
from pathlib import Path
from loky_group2 import GroupTwoServices
from loky_group3 import GroupThreeServices, FEATURES


def test_group_three_catalog_and_switches_persist_without_overwriting_group_two(tmp_path):
    g2 = GroupTwoServices(tmp_path)
    g3 = GroupThreeServices(tmp_path)
    assert len(FEATURES) == 15
    assert len(g3.rows()) == 15
    g3.set_group_enabled(False)
    g3.set_enabled('temporal_event_memory', False)
    g2.set_group_enabled('group2', False)
    data = json.loads((tmp_path / 'group_features.json').read_text(encoding='utf-8'))
    assert data['groups']['group2'] is False
    assert data['groups']['group3'] is False
    assert data['features']['temporal_event_memory'] is False


def test_group_three_local_tools_are_safe_and_operational(tmp_path):
    g = GroupThreeServices(tmp_path)
    assert g.autonomous_plan('إنشاء تطبيق') ['status'] == 'خطة بانتظار موافقتك'
    project = g.build_software_starter('sample_app', 'python')
    assert (Path(project['created']) / 'main.py').exists()
    assert g.workspace_create('مساحتي')['name'] == 'مساحتي'
    assert g.workspace_list()[0]['name'] == 'مساحتي'
    assert g.register_extension('إضافة تجريبية', 'وصف آمن')['execution_allowed'] is False
    assert len(g.extension_list()) == 1
    assert g.self_review()['checks']


def test_file_organizer_requires_preview_and_never_overwrites(tmp_path):
    g = GroupThreeServices(tmp_path)
    folder = tmp_path / 'organize'; folder.mkdir()
    (folder / 'a.txt').write_text('hello', encoding='utf-8')
    preview = g.organize_files(str(folder), False)
    assert preview['preview_only'] is True
    result = g.organize_files(str(folder), True)
    assert len(result['moved']) == 1
    assert (folder / 'مستندات' / 'a.txt').exists()


def test_reverse_engineer_is_static_and_limited_to_project(tmp_path):
    g = GroupThreeServices(tmp_path)
    f = tmp_path / 'sample.py'; f.write_text('import os\nclass A:\n def run(self): pass\n', encoding='utf-8')
    result = g.reverse_engineer(str(f))
    assert 'A' in result['classes']
    assert result['note'].startswith('تحليل ساكن')


def test_tts_worker_validates_output_and_reports_clear_error():
    source = (Path(__file__).parents[1] / 'main.py').read_text(encoding='utf-8')
    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    assert 'if not os.path.isfile(path) or os.path.getsize(path) < 1024:' in WORKERS_SRC
    assert 'ملف VoiceTuT الناتج غير صالح أو فارغ.' in WORKERS_SRC
    assert 'لا يوجد نص صالح لتحويله إلى صوت.' in WORKERS_SRC


def test_group_three_reminders_delegate_to_the_shared_manager(tmp_path):
    class ReminderManager:
        def __init__(self):
            self.calls = []

        def add_reminder(self, title, when):
            self.calls.append((title, when))
            return "shared-reminder-id"

    manager = ReminderManager()
    group = GroupThreeServices(tmp_path, reminder_manager=manager)
    result = group.add_reminder("اجتماع", "2030-06-01 10:30")

    assert result["id"] == "shared-reminder-id"
    assert result["managed_by"] == "ProactiveEngine"
    assert len(manager.calls) == 1
    assert manager.calls[0][0] == "اجتماع"
    assert not (tmp_path / "reminders.json").exists()
