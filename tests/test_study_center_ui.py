"""اختبارات واجهة مركز الدراسة (مرحلة هـ) — بدون PySide6.

تنفّذ show_study_center الحقيقية عبر استخراج AST مع Qt مزيف متزامن
(نفس أسلوب study_harness.run_focus_timer)، وتتحقق من: بناء الأقسام،
توجيه كل زر أمرًا حقيقيًا عبر message_input/send_message، وعقد bind.
"""
import ast
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

UI_PATH = Path(__file__).resolve().parents[1] / "modules" / "ui" / "study_center.py"
MENU_PATH = Path(__file__).resolve().parents[1] / "modules" / "ui" / "study_menu.py"


class Dialog(h._Widget):
    def __init__(self, *a):
        super().__init__(*a)
        self.finished = h._ResultSig()


def run_study_center(base_dir, scenario):
    """ينفّذ show_study_center الحقيقية ويشغّل السيناريو داخل exec()."""
    ctx = types.SimpleNamespace(views=[], buttons=[], routed=[], accepted=0, rejected=0, closed=0)
    suite = StudySuite(base_dir)

    class CtxDialog(Dialog):
        def __init__(self, *a):
            super().__init__(*a)
            ctx.dialog = self
        def exec(self):
            scenario(ctx)
        def accept(self):
            ctx.accepted += 1
            self.finished.fire()
        def reject(self):
            ctx.rejected += 1

    class View(h._Widget):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            ctx.views.append(self)
        def setReadOnly(self, v):
            pass
        def setPlainText(self, t):
            self.text = str(t)

    class Button(h._Button):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.name = ""
            ctx.buttons.append(self)
        def setObjectName(self, n):
            self.name = str(n)

    class MsgInput:
        def setPlainText(self, t):
            ctx.routed.append(str(t))

    class LineInput:
        def __init__(self, *a, **k):
            self.text_value = ""
            ctx.line_inputs.append(self)
        def setObjectName(self, n):
            self.name = str(n)
        def setPlaceholderText(self, t):
            pass
        def text(self):
            return self.text_value
        def clear(self):
            self.text_value = ""

    class CtxTab(h._Widget):
        def addTab(self, widget, title):
            ctx.tabs.append((title, widget))

    ctx.tabs = []
    ctx.line_inputs = []
    ns = {
        "__file__": str(UI_PATH),
        "QDialog": CtxDialog, "QVBoxLayout": h._Widget, "QHBoxLayout": h._Widget,
        "QLabel": h._Widget, "QPushButton": Button, "QTabWidget": CtxTab,
        "QTextEdit": View, "QWidget": h._Widget, "QLineEdit": LineInput,
        "Qt": types.SimpleNamespace(AlignRight=0),
        "message_input": MsgInput(), "send_message": lambda: ctx.routed.append("__sent__"),
    }
    msg_input = ns["message_input"]
    tree = ast.parse(UI_PATH.read_text(encoding="utf-8"))
    body = [n for n in tree.body
            if not (isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("PySide6"))]
    exec(compile(ast.Module(body=body, type_ignores=[]), "study_center_ui_extract", "exec"), ns)
    ns["STUDY_SUITE"] = suite
    ns["window"] = None
    ns["message_input"] = msg_input
    ns["send_message"] = lambda: ctx.routed.append("__sent__")
    ns["show_study_center"]()
    return ctx, suite


EXPECTED_TABS = ["اليوم", "المقررات", "البطاقات والامتحانات", "الخطط التكيفية",
                 "دفتر الأخطاء", "خريطة الإتقان", "ملف المتعلم", "التقارير", "المعلّم الذكي"]


def test_study_center_ui_builds_sections_and_routes_commands(tmp_path):
    def scenario(ctx):
        assert [t for t, _ in ctx.tabs] == EXPECTED_TABS
        joined = "\n".join(v.text for v in ctx.views)
        assert "سلسلة الاستمرار" in joined
        assert "بطاقات مستحقة" in joined
        assert "الإتقان يُحتسب من الإجابات المستقلة فقط" in joined
        for button in ctx.buttons:
            button.click()
        ctx.dialog.reject()

    ctx, _suite = run_study_center(tmp_path, scenario)
    assert ctx.rejected >= 1
    assert "__sent__" in ctx.routed
    for command in ("راجع بطاقاتي", "خطة اليوم", "حصاد اليوم", "تقدمي الدراسي",
                    "اعمل اختبار تشخيصي", "اعمل امتحان سريع 5 سؤال",
                    "اعمل درس علاجي", "تقييم المستوايا", "حدّث خطتي"):
        assert command in ctx.routed, command


def test_study_center_tutor_tab_routes_session_commands(tmp_path):
    def scenario(ctx):
        tutor_tab = ctx.tabs[-1][1]
        start = [b for b in ctx.buttons if b.name == "tutorStart"]
        answer = [b for b in ctx.buttons if b.name == "tutorAnswer"]
        hint = [b for b in ctx.buttons if b.name == "tutorHint"]
        reveal = [b for b in ctx.buttons if b.name == "tutorReveal"]
        assert start and answer and hint and reveal, "أزرار جلسة المعلّم الأربعة موجودة"
        question_input, answer_input = ctx.line_inputs[0], ctx.line_inputs[1]
        question_input.text_value = "جسم كتلته 3 كجم يتسارع 4 م/ث²"
        start[0].click()
        question_input.text_value = "   "
        start[0].click()
        answer_input.text_value = "12"
        answer[0].click()
        hint[0].click()
        reveal[0].click()
        ctx.dialog.reject()

    ctx, _suite = run_study_center(tmp_path, scenario)
    assert "درّسني: جسم كتلته 3 كجم يتسارع 4 م/ث²" in ctx.routed
    assert "إجابة المعلّم: 12" in ctx.routed
    assert "تلميح المعلّم" in ctx.routed
    assert "كشف الخطوة" in ctx.routed
    assert "درّسني: " not in [r for r in ctx.routed if r.startswith("درّسني: ") and r == "درّسني: "], \
        "المسألة الفارغة لا تُرسل"


def test_study_center_footer_next_action_routes_first(tmp_path):
    def scenario(ctx):
        go = [b for b in ctx.buttons if b.name == "studyCenterNext"]
        assert go, "زر الخطوة التالية غير موجود"
        go[0].click()
        ctx.dialog.reject()

    ctx, _suite = run_study_center(tmp_path, scenario)
    assert ctx.routed[0] == "تقدمي الدراسي"
    assert ctx.routed[1] == "__sent__"


def test_study_center_bind_contract_is_fail_closed():
    tree = ast.parse(UI_PATH.read_text(encoding="utf-8"))
    body = [n for n in tree.body
            if not (isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("PySide6"))]
    ns = {"__file__": str(UI_PATH)}
    exec(compile(ast.Module(body=body, type_ignores=[]), "study_center_bind_extract", "exec"), ns)
    with pytest.raises(TypeError):
        ns["bind"](STUDY_SUITE=object(), message_input=object(), send_message=object())
    with pytest.raises(TypeError):
        ns["bind"](STUDY_SUITE=object(), message_input=object(), send_message=object(),
                   study_center_button=object(), window=object(), extra=1)
    ns["bind"](STUDY_SUITE="s", message_input="m", send_message="f",
               study_center_button="b", window="w")
    assert ns["bound"]() == {"STUDY_SUITE": "s", "message_input": "m", "send_message": "f",
                             "study_center_button": "b", "window": "w"}


def test_study_menu_opens_study_center_via_lazy_import():
    src = MENU_PATH.read_text(encoding="utf-8")
    assert "('افتح مركز الدراسة', '__study_center__')" in src
    assert "from modules.ui.study_center import show_study_center" in src


def test_main_binds_study_center_services():
    main_src = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.study_center import bind as _bind_study_center_services" in main_src
    assert "_bind_study_center_services(STUDY_SUITE=STUDY_SUITE," in main_src
    assert "study_center_button=study_tools_button," in main_src
