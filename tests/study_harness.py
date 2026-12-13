"""Headless harness: runs the REAL study code paths of main.py (command router, worker modes,
study menu, focus timer) without PySide6, by extracting those definitions with ast and
executing them against a synchronous fake QThread."""
import ast, os, re, sys, types, tempfile, shutil
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
WORKERS_PATH = ROOT / 'modules' / 'workers' / 'background.py'
sys.path.insert(0, str(ROOT))
from loky_study_suite import StudySuite, StudySuiteError
from loky_media_study_tools import (MediaStudyTools, MediaStudyError, parse_mcq_answers, clean_reply_for_pdf,
                                    parse_image_request, parse_image_generation_request)
from loky_extras import export_office, parse_export_request, parse_office_request, build_office_prompt

WANT_FUNCS = {'_parse_study_answers', 'handle_media_study_command', '_launch_media_study', 'on_media_study_reply', 'normalize_arabic_numbers',
              '_last_image_context', '_gallery_text', '_variants_job'}
WANT_CLASSES = {'MediaStudyWorker'}

class FakeSignal:
    def __init__(self): self.cbs = []
    def connect(self, cb): self.cbs.append(cb)
    def emit(self, *a):
        for cb in self.cbs: cb(*a)

class QThread:
    def __init__(self): pass
    def start(self): self.run(); self.finished.emit() if hasattr(self.finished,'emit') else None
    def isRunning(self): return False
    def isInterruptionRequested(self): return False
    def requestInterruption(self): pass

def Signal(*a):
    return None

def load(base_dir, llm=None, privacy=None):
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    # عمال الخلفية مستخرجة إلى modules/workers/background.py (المرحلة الثالثة).
    src += '\n' + (ROOT / WORKERS_PATH).read_text(encoding='utf-8')
    # معالجات الأوامر مستخرجة إلى modules/services/commands.py (المرحلة الثالثة).
    src += '\n' + (ROOT / 'modules' / 'services' / 'commands.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    body = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in WANT_FUNCS: body.append(node)
        elif isinstance(node, ast.ClassDef) and node.name in WANT_CLASSES: body.append(node)
        elif isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == '_PENDING_IMAGE' for t in node.targets): body.append(node)
    mod = ast.Module(body=body, type_ignores=[])
    # توجيه أوامر خدمات الصوت يعيش في main.py خلف استيراد حقيقي؛ harness بيجلب
    # المطابقات الحقيقية ليبقى الاختبار على نفس عقد التوجيه، مع بديل محايد لو
    # الوحدة الاختيارية غير المتاحة.
    try:
        from loky_voice_services import (match_voice_start_command,
                                         match_voice_stop_command)
    except ImportError:
        match_voice_start_command = lambda text: None
        match_voice_stop_command = lambda text: None
    log = {'chat': [], 'launched': [], 'results': [], 'errors': []}
    attachments = []
    conversation = []
    ns = {
        're': re, 'Path': Path, 'datetime': datetime, 'QThread': QThread, 'Signal': Signal,
        'StudySuite': StudySuite, 'MediaStudyTools': MediaStudyTools, 'MediaStudyError': MediaStudyError,
        'parse_mcq_answers': parse_mcq_answers, 'clean_reply_for_pdf': clean_reply_for_pdf,
        'export_office': export_office, 'parse_export_request': parse_export_request,
        'parse_office_request': parse_office_request, 'build_office_prompt': build_office_prompt,
        'BASE_DIR': Path(base_dir), 'os': os,
        'parse_image_request': parse_image_request, 'parse_image_generation_request': parse_image_generation_request,
        'DEFAULT_VOICE': __import__('luna_voice_profiles').DEFAULT_VOICE,
        'STUDY_SUITE': StudySuite(base_dir, llm=llm),
        'MEDIA_STUDY': MediaStudyTools(base_dir, llm=llm),
        'MODEL_ROUTER': types.SimpleNamespace(provider='groq'),
        'PARTIAL_FEATURES': types.SimpleNamespace(state={'privacy_mode': privacy or 'normal'}),
        'media_study_worker': None,
        'add_chat_message': lambda who, text, color=None: log['chat'].append((who, text)),
        'attachments_ref': lambda: attachments,
        'conversation_ref': lambda: conversation,
        'finish_attached_files': lambda: None, 'set_busy': lambda b: None,
        'notify_if_background': lambda *a, **k: None,
        'match_voice_start_command': match_voice_start_command,
        'match_voice_stop_command': match_voice_stop_command,
        '_launch_tool_agent': lambda prompt: log['launched'].append(('tool_agent', prompt)),
        'show_study_focus_timer': lambda m=25: log['launched'].append(('timer', m)),
    }
    exec(compile(mod, 'main_extract', 'exec'), ns)
    # Patch the worker so signals work synchronously
    W = ns['MediaStudyWorker']
    orig_init = W.__init__
    def init(self, mode, payload):
        self.result_ready = FakeSignal(); self.error_ready = FakeSignal(); self.finished = FakeSignal()
        self.mode = str(mode); self.payload = dict(payload or {})
    W.__init__ = init
    def launch(mode, payload):
        w = W(mode, payload)
        w.result_ready.connect(lambda t: log['results'].append((mode, t)))
        w.error_ready.connect(lambda t: log['errors'].append((mode, t)))
        log['launched'].append((mode, payload))
        w.run()
        return True
    ns['_launch_media_study'] = launch
    # re-exec handle fn to bind new launch (functions look up globals dynamically, so fine)
    return ns, log

def menu_items():
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    m = re.search(r"def show_study_tools_menu\(\):.*?menu\.exec", src, re.S)
    block = m.group(0)
    items = re.findall(r"\('([^']+)',\s*'([^']+)'\)", block)
    return items


# ---------------------------------------------------------------- focus timer with fake Qt
class _Sig:
    def __init__(self): self.cbs = []
    def connect(self, cb): self.cbs.append(cb)
    def fire(self):
        for cb in list(self.cbs): cb()

class _ResultSig(_Sig):
    def fire(self, result=0):
        for cb in list(self.cbs): cb(result)

class _Widget:
    def __init__(self, *a, **k): self.text = a[0] if a and isinstance(a[0], str) else ''; self.enabled = True
    def __getattr__(self, name):
        if name.startswith(('set', 'add', 'insert', 'install')):
            return lambda *a, **k: None
        raise AttributeError(name)
    def setText(self, t): self.text = t
    def setEnabled(self, v): self.enabled = bool(v)

class _Button(_Widget):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.clicked = _Sig()
    def click(self): self.clicked.fire()

class _Timer:
    def __init__(self, *a): self.timeout = _Sig(); self.active = False
    def setInterval(self, ms): pass
    def start(self): self.active = True
    def stop(self): self.active = False

def run_focus_timer(base_dir, minutes, scenario):
    """Execute the real show_study_focus_timer; *scenario(ctx)* plays the user's clicks."""
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    src += '\n' + (ROOT / 'modules' / 'ui' / 'study_menu.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'show_study_focus_timer')
    ctx = types.SimpleNamespace(buttons=[], timer=None, labels=[], messages=[], focus_calls=[])

    def fake_start_focus_session(*a, **k):
        ctx.focus_calls.append(('start',) + a); return {}

    def fake_stop_focus_session():
        ctx.focus_calls.append(('stop',)); return ''
    class Dialog(_Widget):
        def __init__(self, *a):
            super().__init__(); ctx.dialog = self
            self.finished = _ResultSig()
        def exec(self): scenario(ctx)
        def accept(self): self.finished.fire()
    class Button(_Button):
        def __init__(self, *a, **k): super().__init__(*a, **k); ctx.buttons.append(self)
    class Label(_Widget):
        def __init__(self, *a, **k): super().__init__(*a, **k); ctx.labels.append(self)
    def make_timer(*a):
        ctx.timer = _Timer(*a); return ctx.timer
    class Msg:
        @staticmethod
        def information(*a): ctx.messages.append(a)
    suite = StudySuite(base_dir)
    ns = {'QDialog': Dialog, 'QVBoxLayout': _Widget, 'QHBoxLayout': _Widget, 'QLabel': Label, 'QPushButton': Button,
          'QTimer': make_timer, 'QMessageBox': Msg, 'Qt': types.SimpleNamespace(AlignCenter=0), 'window': None,
          'STUDY_SUITE': suite, 'start_focus_session': fake_start_focus_session,
          'stop_focus_session': fake_stop_focus_session}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), 'timer_extract', 'exec'), ns)
    ns['show_study_focus_timer'](minutes)
    return suite, ctx


def menu_items():
    """(label, prompt) pairs from the real show_study_tools_menu source."""
    src = (ROOT / 'modules' / 'ui' / 'study_menu.py').read_text(encoding='utf-8')
    block = re.search(r"def show_study_tools_menu\(\):.*?menu\.exec", src, re.S).group(0)
    start = block.index("add_group('📖")
    return re.findall(r"\('([^']+)',\s*'([^']+)'\)", block[start:])
