import ast
import re
from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / 'main.py'
MODULE = Path(__file__).resolve().parents[1] / 'modules' / 'services' / 'chat_runtime.py'
from main_source import main_source as _main_source
SOURCE = _main_source()
TREE = ast.parse(SOURCE)
TITLE_NODE = next(
    node for node in ast.parse(MODULE.read_text(encoding='utf-8')).body
    if isinstance(node, ast.FunctionDef) and node.name == 'make_conversation_title'
)
_NAMESPACE = {'re': re}
exec(compile(ast.Module(body=[TITLE_NODE], type_ignores=[]), str(MODULE), 'exec'), _NAMESPACE)
make_conversation_title = _NAMESPACE['make_conversation_title']


def test_title_uses_topic_words_not_opening_filler():
    assert make_conversation_title('ممكن تقولي ازاي اعمل نسخة احتياطية للمشروع؟') == 'نسخة احتياطية للمشروع'
    assert make_conversation_title('عايز اعرف حالة النظام والموارد') == 'حالة النظام والموارد'
    assert make_conversation_title('اشرح لي طريقة تطوير واجهة البرنامج') == 'طريقة تطوير واجهة البرنامج'


def test_startup_creates_fresh_session_and_preserves_history():
    assert "CHAT_DATA['sessions'].append(_startup_session)" in SOURCE
    assert "CHAT_DATA['active_id'] = _startup_session['id']" in SOURCE


def test_chat_list_has_right_click_delete_menu():
    assert 'chat_list.setContextMenuPolicy(Qt.CustomContextMenu)' in SOURCE
    assert 'chat_list.customContextMenuRequested.connect(manage_chat_context_menu)' in SOURCE
    assert 'delete_chat_session(item)' in SOURCE


def test_operational_group_is_reachable_from_skills_center():
    assert 'operational_skills_button.clicked.connect(open_group_one_center)' in SOURCE


def test_group_two_is_integrated_with_legacy_group_switches():
    from main_source import main_source as _main_source
    text = _main_source()
    assert 'open_group_two_center' in text
    assert 'تشغيل ميزات المجموعة الأولى (القديمة)' in text
    assert 'تشغيل ميزات المجموعة الثانية' in text
    assert 'GROUP_TWO.set_group_enabled' in text

def test_ai_worker_streams_visible_deltas_to_non_persistent_preview():
    assert 'worker.delta_ready.connect(on_ai_stream_delta)' in SOURCE
    assert 'worker.stream_reset.connect(clear_ai_stream_preview)' in SOURCE
    assert 'def on_ai_stream_delta(piece: str):' in SOURCE
    assert 'def clear_ai_stream_preview():' in SOURCE
    assert 'clear_ai_stream_preview()' in SOURCE
    assert 'cursor.insertText(piece)' in SOURCE
    assert 'stream_preview.ensureCursorVisible()' in SOURCE



def test_projects_selector_is_bound_to_the_active_conversation():
    # ويدجت القائمة تعيش في projects_page (دفعة استخراج الواجهة) باسم كائن موثق،
    # وmain.py يربطها عبر project_combo.
    PROJECTS_PAGE = Path(__file__).resolve().parents[1] / 'modules' / 'ui' / 'projects_page.py'
    assert 'activeProjectCombo' in PROJECTS_PAGE.read_text(encoding='utf-8')
    assert '_projects_panel.project_combo' in SOURCE
    assert '_select_active_project' in SOURCE
    assert '_refresh_projects_sidebar()' in SOURCE
    assert 'session.get("project_id", "")' in SOURCE
    assert '_active_project_system_context()' in SOURCE


def test_project_metadata_writes_require_operation_bound_central_approval():
    assert '_grant_agent_permission("fs_write", description)' in SOURCE
    assert '_luna_gate.require("fs_write", description, origin="user")' in SOURCE

def test_project_prompt_context_waits_until_chat_history_is_loaded():
    assert 'if not chat_data().get("sessions"):' in SOURCE

def test_deleting_and_forking_project_chats_keep_project_index_consistent():
    assert 'PROJECT_WORKSPACES.remove_conversation(project_id' in SOURCE
    assert 'PROJECT_WORKSPACES.add_conversation(_source_project_id' in SOURCE
    # تفريغ project_id للفرع انتقل إلى chat_runtime (المالك الفعلي للحالة).
    assert "fork['project_id'] = ''" in MODULE.read_text(encoding='utf-8')
    assert 'project_chat_unlink_error' in SOURCE
def test_deleting_a_chat_handles_an_already_removed_project_safely():
    assert "project_still_exists = False" in SOURCE
    assert "if project_still_exists:" in SOURCE

