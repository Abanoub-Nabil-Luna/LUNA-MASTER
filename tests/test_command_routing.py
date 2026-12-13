"""Routing regression test: runs the REAL handle_media_study_command from main.py with stubbed UI and workers."""
"""Routing test: run the REAL handle_media_study_command from main.py with stubbed UI/workers."""
import ast, builtins, re, sys
from unittest.mock import MagicMock
from pathlib import Path as _P
ROOT = _P(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import loky_extras as ex
from loky_media_study_tools import clean_reply_for_pdf, parse_image_request, parse_image_generation_request

src = (ROOT / 'main.py').read_text(encoding='utf-8')
# معالجات الأوامر مستخرجة إلى modules/services/commands.py (المرحلة الثالثة).
src += '\n' + (ROOT / 'modules' / 'services' / 'commands.py').read_text(encoding='utf-8')
tree = ast.parse(src)
funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
need = ['handle_media_study_command', 'normalize_arabic_numbers']
code = '\n\n'.join(ast.get_source_segment(src, funcs[n]) for n in need)

calls = []
def rec(name, ret=None):
    def f(*a, **k):
        calls.append(name); return ret
    return f

_route_attachments = []
ns = {n: MagicMock() for n in {x.id for f in map(funcs.get, ['handle_media_study_command']) for x in ast.walk(f)
                                 if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)}}
for n in dir(builtins): ns.pop(n, None)
ns.update(re=re, os=__import__('os'), Path=__import__('pathlib').Path, datetime=__import__('datetime').datetime,
          parse_export_request=ex.parse_export_request, parse_office_request=ex.parse_office_request,
          clean_reply_for_pdf=clean_reply_for_pdf, parse_image_request=parse_image_request,
          parse_image_generation_request=parse_image_generation_request, _PENDING_IMAGE={'waiting': False, 'count': 1}, OFFICE_LABELS={'docx': 'Word', 'pptx': 'PowerPoint', 'xlsx': 'Excel'},
          PARTIAL_FEATURES=MagicMock(state={}), attachments_ref=lambda: _route_attachments,
          NEW_FEATURES_HELP='help', AGENT_LEVEL_NAMES={'قراءة': 'read', 'سؤال': 'ask', 'تلقائي': 'auto'},
          AGENT_LEVEL_HELP={'read': 'r', 'ask': 'a', 'auto': 'u'})
for name in ['add_chat_message', 'finish_attached_files', '_run_func', '_launch_media_study', '_launch_screen_explain',
             '_launch_eval', '_launch_tool_agent', '_launch_computer_agent', '_gallery_text', '_variants_job',
             '_office_link']:
    ns[name] = rec(name)
ns['_last_image_context'] = lambda *a, **k: None
ns['_confirm_dialog'] = lambda q: (calls.append('confirm'), True)[1]
ns['active_session'] = lambda: {'messages': [{'sender': 'LOKY', 'message': '# عنوان\n' + 'نص طويل كفاية للتحويل ' * 5}]}
# مطابقات أوامر خدمات الصوت الحقيقية: handle_media_study_command بيوجّه كل رسالة
# خلالها أولًا، والـMagicMock الافتراضي كان بيرجّع قيمة صادقة فبيسرق التوجيه.
try:
    from loky_voice_services import (match_voice_start_command as _vstart,
                                     match_voice_stop_command as _vstop)
except ImportError:
    _vstart = lambda text: None
    _vstop = lambda text: None
ns['match_voice_start_command'] = _vstart
ns['match_voice_stop_command'] = _vstop
ns['MEDIA_STUDY'] = MagicMock(); ns['MEDIA_STUDY'].image_gallery.return_value = [{'kind': 'generate', 'prompt': 'قطة', 'path': 'x'}]
ns['MEDIA_STUDY'].image_usage_text.return_value = 'u'
ns['STUDY_SUITE'] = MagicMock(); ns['STUDY_SUITE'].list_flashcards.return_value = []
ns['proactive'] = MagicMock(); ns['proactive'].list_reminders.return_value = []
exec(code, ns)
handle = ns['handle_media_study_command']

def route(text, attach=None, private=False):
    calls.clear(); ns['attachments_ref']()[:] = attach or []
    ns['PARTIAL_FEATURES'].state = {'privacy_mode': 'private' if private else 'normal'}
    try:
        consumed = handle(text)
    except Exception as e:
        return f'EXC {type(e).__name__}: {e}', []
    return consumed, list(calls)

IMG = [{'path': '/tmp/a.png', 'name': 'a.png', 'kind': 'image'}]
cases = [
 # (text, attach, expected_consumed, must_call, must_not_call)
 ('حوّل الرد إلى وورد', None, True, '_run_func', '_launch_media_study'),
 ('حول ده لباوربوينت', None, True, '_run_func', None),
 ('اعمله اكسل', None, True, '_run_func', None),
 ('اعمل عرض تقديمي عن البراكين', None, True, '_run_func', None),
 ('اعملي 3 صور لقطة على القمر', None, True, '_run_func', '_launch_media_study'),
 ('اعمل ٤ صور لبرج القاهرة', None, True, 'confirm', None),
 ('اعملي صوره قطة على القمر', None, True, '_launch_media_study', '_run_func'),
 ('ابعتلي صورة شاملة للمجموعة الشمسية', None, True, '_launch_media_study', '_run_func'),
 ('ارسملي قطة', None, True, '_launch_media_study', None),
 ('ابعتلي صورة', None, True, 'add_chat_message', '_launch_media_study'),
 ('please send me an image of the solar system', None, True, '_launch_media_study', None),
 ('معرض الصور', None, True, 'add_chat_message', None),
 ('تكلفة الصور', None, True, 'add_chat_message', None),
 ('كرر الصورة رقم 1', None, True, '_launch_media_study', None),
 ('كرر الصورة رقم 9', None, True, 'add_chat_message', '_launch_media_study'),
 ('شيل الخلفية من الصورة', IMG, True, '_run_func', '_launch_media_study'),
 ('عدل الصورة خلي السما ليلا', IMG, True, '_run_func', None),
 ('اشرح الشاشة', None, True, '_launch_screen_explain', None),
 ('ايه الخطأ ده؟', None, True, '_launch_screen_explain', None),
 ('اشرح الشاشة: ليه الايرور ده؟', None, True, '_launch_screen_explain', None),
 ('سلسلتي', None, True, 'add_chat_message', None),
 ('تحدي اليوم', None, True, 'add_chat_message', None),
 ('إجابات التحدي', None, True, 'add_chat_message', None),
 ('ملخص اليوم', None, True, 'add_chat_message', None),
 ('ايه الجديد', None, True, 'add_chat_message', None),
 ('نفذ على الجهاز: افتح الملاحظات', None, True, '_launch_computer_agent', '_run_func'),
 ('وكيل: احسب 2+2', None, True, '_launch_tool_agent', None),
 ('اختبر ذكاءك', None, True, '_launch_eval', None),
 ('مستوى الوكيل قراءة', None, True, 'add_chat_message', None),
 # privacy: nothing cloud-bound may start
 ('اعملي 3 صور قطة', None, True, 'add_chat_message', '_run_func'),
 ('عدل الصورة خلي السما ليلا', IMG, True, 'add_chat_message', '_run_func'),
 ('كرر الصورة رقم 1', None, True, 'add_chat_message', '_launch_media_study'),
]
# negatives: must NOT be hijacked by the new commands
negatives = ['ازاي اعمل صورة في كانفا؟', 'هل تقدر تولد صور؟', 'اشرح شاشة تسجيل الدخول في التطبيق', 'اعمل ملخص عن الدرس', 'اعمل pdf عن الصخور', 'حوّل الرد إلى PDF',
             'ازيك يا لوكي', 'اعمل عرض', 'شيل الخلفية من الصورة']  # last: no attachment -> not an edit
new_stubs = {'_run_func', '_launch_screen_explain', 'confirm'}
bad = 0
for i, (text, attach, consumed, must, not_) in enumerate(cases):
    private = i >= len(cases) - 3
    got, called = route(text, attach, private)
    ok = got is consumed and (must in called) and (not_ is None or not_ not in called)
    if not ok: bad += 1
    print(('PASS' if ok else 'FAIL'), ('[private] ' if private else '') + text, '->', got, called)
for text in negatives:
    got, called = route(text)
    hijacked = bool(new_stubs & set(called)) and text != 'اعمل عرض'
    if text == 'اعمل عرض': hijacked = False  # (this one converts the last reply: allowed)
    if hijacked: bad += 1
    print(('FAIL' if hijacked else 'PASS'), '[negative]', text, '->', got, called)
print('BAD =', bad)


def test_command_routing():
    assert bad == 0
