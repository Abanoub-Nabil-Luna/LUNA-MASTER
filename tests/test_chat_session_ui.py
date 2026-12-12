import ast
import re
from pathlib import Path

MAIN = Path(__file__).resolve().parents[1] / 'main.py'
SOURCE = MAIN.read_text(encoding='utf-8')
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ('study_menu', 'feature_centers', 'integrations_center', 'semantic_memory_page'):
    SOURCE = SOURCE + '\n' + (Path(__file__).resolve().parents[1] / 'modules' / 'ui' / (_extracted_ui + '.py')).read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)
TITLE_NODE = next(
    node for node in TREE.body
    if isinstance(node, ast.FunctionDef) and node.name == 'make_conversation_title'
)
_NAMESPACE = {'re': re}
exec(compile(ast.Module(body=[TITLE_NODE], type_ignores=[]), str(MAIN), 'exec'), _NAMESPACE)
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
    from pathlib import Path
    text = Path(__file__).resolve().parents[1].joinpath('main.py').read_text(encoding='utf-8')
    for _extracted_ui in ('study_menu', 'feature_centers', 'integrations_center', 'semantic_memory_page'):
        text = text + '\n' + Path(__file__).resolve().parents[1].joinpath('modules', 'ui', _extracted_ui + '.py').read_text(encoding='utf-8')
    assert 'open_group_two_center' in text
    assert 'تشغيل ميزات المجموعة الأولى (القديمة)' in text
    assert 'تشغيل ميزات المجموعة الثانية' in text
    assert 'GROUP_TWO.set_group_enabled' in text
