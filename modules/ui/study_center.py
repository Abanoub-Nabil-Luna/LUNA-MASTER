# -*- coding: utf-8 -*-
"""مركز الدراسة — نافذة مساحة المذاكرة (مرحلة هـ).

مساحة دراسة موحدة فوق StudySuite: اليوم (مستحق البطاقات ومهام الخطة والخطوة
التالية)، المقررات، البطاقات والامتحانات، دفتر الأخطاء، وخريطة الإتقان.
كل زر يوجّه أمرًا حقيقيًا عبر موجّه الأوامر الموجود (message_input + send_message)
فلا منطق مكرر خارج المسارات المختبَرة.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QTabWidget, QTextEdit,
                               QVBoxLayout, QWidget)

STUDY_ROOT = Path(__file__).resolve().parents[1] / "study"
if str(STUDY_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDY_ROOT))

REQUIRED = (
    "STUDY_SUITE",
    "message_input",
    "send_message",
    "study_center_button",
    "window",
)
_bound: dict = {}

STUDY_SUITE = None
message_input = None
send_message = None
study_center_button = None
window = None
STUDY_CENTER_ANCHOR = None


def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f"study_center bind: missing={missing} extra={extra}")
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    return dict(_bound)


def _section_text(title: str, lines: list[str]) -> str:
    body = [line for line in lines if str(line).strip()]
    return title + "\n" + "\n".join(f"• {line}" if not str(line).startswith(("•", "#")) else line
                                    for line in body) if body else title + "\nلا يوجد شيء بعد."


def _today_lines(today: dict, proactive: dict | None = None) -> list[str]:
    streak = today.get("streak", {}) or {}
    lines = [
        f"سلسلة الاستمرار: {streak.get('current', 0)} يوم (الإجمالي {streak.get('total_days', 0)}).",
        f"دقائق المذاكرة النهاردة: {today.get('study_minutes', 0)} — بطاقات مراجعة: {today.get('cards_reviewed', 0)} — محاولات اختبار: {today.get('quiz_attempts', 0)}.",
        f"بطاقات مستحقة الآن: {today.get('due_cards', 0)}.",
    ]
    for sample in today.get("due_card_samples", [])[:3]:
        lines.append(f"بطاقة: {sample.get('question', '')}")
    for task in today.get("agenda", [])[:5]:
        mark = "متأخرة" if task.get("overdue") else "اليوم"
        lines.append(f"مهمة {mark}: {task.get('topic', '')} ({task.get('minutes', 0)} دقيقة) — {task.get('subject', '')}")
    if proactive and not proactive.get("enabled", True):
        lines.append("التوصيات الاستباقية متوقفة بأمر المستخدم.")
    else:
        for rec in (proactive or {}).get("recommendations", [])[:5]:
            lines.append(f"توصية [{rec.get('id', '')}]: {rec.get('message', '')}")
    return lines


def _courses_lines(courses: list[dict]) -> list[str]:
    lines = []
    for course in courses:
        notebooks = f" — دفاتر: {', '.join(course['notebooks'])}" if course.get("notebooks") else ""
        exam = f" — امتحان: {course['exam_date']}" if course.get("exam_date") else ""
        lines.append(f"{course['subject']}: {course['sources']} مصادر، {course['cards']} بطاقة "
                     f"({course['cards_due']} مستحقة){notebooks}{exam} — آخر مادة: {course['last_source']}")
    return lines


def _cards_exams_lines(snapshot: dict) -> list[str]:
    today = snapshot["today"]
    lines = [f"بطاقات مستحقة: {today.get('due_cards', 0)} — راجعها من زر المراجعة."]
    for exam in snapshot["exams"]:
        readiness = exam.get("readiness")
        score = f"— الجاهزية: {readiness}% ({exam.get('band', '')})" if readiness is not None else "— الجاهزية: لا تقييم بعد (اعمل امتحان تشخيصي)"
        lines.append(f"امتحان {exam['subject']}: بعد {exam['days_left']} يوم {score} "
                     f"— مهام مستحقة: {exam['due_tasks']} — {exam['first_task']}")
        if exam.get("advice"):
            lines.append(f"نصيحة: {exam['advice']}")
    return lines


def _errors_lines(notebook: dict) -> list[str]:
    lines = []
    for entry in notebook.get("topics_with_errors", []):
        kinds = "، ".join(f"{e['type']} ({e['count']})" for e in entry["recurring_errors"])
        lines.append(f"{entry['topic']} — إتقان {entry['mastery']}% — أخطاء متكررة: {kinds}")
        risk = entry.get("misconception_risk")
        if risk:
            lines.append(f"    ⚠ احتمال مفهوم خاطئ متكرر: «{risk['type']}» تكرر {risk['count']} مرات "
                         "وسلسلة تثبيتك صفر — جرّب درس علاجي للموضوع ده.")
    for card in notebook.get("error_cards_due", []):
        lines.append(f"بطاقة خطأ مستحقة: {card.get('question', '')}")
    if not lines:
        lines.append("مفيش أخطاء متكررة مسجلة — كمّل مذاكرة عادي.")
    return lines


def _mastery_lines(mastery: dict) -> list[str]:
    lines = [f"الإتقان يُحتسب من الإجابات المستقلة فقط (حد الضعف: {mastery.get('threshold', 60)}%)."]
    for topic in mastery.get("topics", []):
        mark = "⚠ ضعيف" if topic.get("weak") else "✔"
        extras = []
        if topic.get("hinted"):
            extras.append(f"بتلميح: {topic['hinted']}")
        if topic.get("revealed"):
            extras.append(f"بعد كشف الحل: {topic['revealed']}")
        suffix = f" ({'، '.join(extras)})" if extras else ""
        independent = topic.get("independent_attempts", topic.get("attempts", 0))
        lines.append(f"{mark} {topic['topic']}: {topic['mastery']}% من {independent} محاولة مستقلة{suffix}")
    weak_order = mastery.get("weak_order", []) or []
    if weak_order:
        lines.append("ترتيب المراجعة المقترح حسب المتطلبات السابقة:")
        for i, item in enumerate(weak_order, 1):
            prereq = '، '.join(item.get('prerequisites', [])) or 'لا متطلبات'
            lines.append(f"    {i}. {item['topic']} — إتقان {item['mastery']}% (المتطلبات: {prereq})")
        lines.append("لربط متطلب سابق اكتب: اربط: الموضوع الأول قبل الموضوع الثاني.")
    return lines


def _profile_lines(profile: dict) -> list[str]:
    lines = ["الإجابات بعد كشف الحل لا تُحتسب إتقانًا — الأرقام من محاولاتك الفعلية.",
             "«احتمال الإتقان» تقدير BKT من إجاباتك المستقلة، ومعه درجة الثقة وحجم العينة."]
    for topic in profile.get("topics", []):
        lines.append(f"{topic['topic']}"
                     f"{' — ' + topic['subject'] if topic.get('subject') else ''}"
                     f": إتقان {topic['mastery']}% — مستقلة {topic['attempts']}"
                     f"، بتلميح {topic['hinted']} (صح {topic['hinted_correct']})"
                     f"، بعد كشف {topic['revealed']} — محاولات مسجلة: {topic['raw_attempts']}")
        p_known = topic.get("bkt_p_known")
        if p_known is None:
            lines.append(f"    تقدير الإتقان: لا يوجد بعد — {topic.get('confidence', 'أدلة غير كافية')}.")
        else:
            relearn = topic.get("relearning", {}) or {}
            gate = "متقن ✔" if topic.get("mastered") else "لسه مش متقن"
            lines.append(f"    تقدير الإتقان (BKT): {round(p_known * 100)}% — {gate}"
                         f" — الثقة: {topic.get('confidence', '')}"
                         f" — سلسلة تثبيت: {relearn.get('streak', 0)} (الأفضل {relearn.get('best_streak', 0)}).")
    if not lines[2:]:
        lines.append("لسه مفيش إجابات مسجلة — ابدأ باختبار تشخيصي أو جلسة مع المعلّم.")
    return lines


def _plans_lines(plans: list[dict]) -> list[str]:
    lines = []
    for plan in plans:
        done = f"منجز {plan['items_done']}/{plan['items_total']}"
        due = []
        if plan.get("due_today"):
            due.append(f"اليوم {plan['due_today']}")
        if plan.get("overdue"):
            due.append(f"متأخرة {plan['overdue']}")
        due_text = f" — مستحقة: {'، '.join(due)}" if due else ""
        exam = f" — امتحان: {plan['exam_date']}" if plan.get("exam_date") else ""
        nxt = f" — التالي: {plan['next_topic']}" if plan.get("next_topic") else ""
        lines.append(f"{plan['subject']}: {done}{due_text}{exam}{nxt}")
    if not lines:
        lines.append("مفيش خطط بعد — اكتب مثلًا: «خطة مذاكرة رياضيات امتحان 2027-01-20».")
    return lines


def _tutor_lines(tutor: dict) -> list[str]:
    if not tutor.get("active") and tutor.get("status") not in ("active", "paused"):
        return ["مفيش جلسة معلّم مفتوحة. اكتب مسألتك في الخانة واضغط «ابدأ الجلسة» — "
                "المعلّم بشرح خطوة واحدة في كل مرة، والإجابة النهائية مش بتتقال قبل محاولتك."]
    lines = [f"الجلسة: {tutor.get('question', '')}",
             f"الخطوة {tutor.get('step', 0)} من {tutor.get('steps_total', 0)}"
             f" — محاولات خاطئة: {tutor.get('wrong_attempts', 0)}"
             f" — تلميحات مستخدمة: {tutor.get('hints_used', 0)}."]
    engine = tutor.get("verification_engine", "")
    if engine:
        lines.append(f"التحقق الحسابي: {engine} (محلي، من غير نموذج).")
    lines.append("الإجابات المستقلة بس هي اللي تتحسب في ملف تعلمك؛ الكشف الصريح لا يُحتسب إتقانًا.")
    return lines


def _reports_lines(reports: dict) -> list[str]:
    totals = reports.get("totals", {}) or {}
    streak = reports.get("streak", {}) or {}
    lines = [
        f"سلسلة الاستمرار: {streak.get('current', 0)} يوم (إجمالي {streak.get('total_days', 0)} يوم).",
        f"نهاردة: {reports.get('today_minutes', 0)} دقيقة مذاكرة — {reports.get('today_cards', 0)} بطاقة مراجعة.",
        f"الإجمالي: {totals.get('sources', 0)} مصدر — {totals.get('flashcards', 0)} بطاقة"
        f" ({totals.get('cards_due', 0)} مستحقة) — {totals.get('quizzes', 0)} اختبار"
        f" ({totals.get('quiz_attempts', 0)} محاولة).",
        f"مهام الخطط: {totals.get('plan_items_done', 0)}/{totals.get('plan_items_total', 0)} منجزة"
        f" — وقت المذاكرة الكلي: {totals.get('study_hours', 0)} ساعة.",
        f"فجوات تعلم مسجلة: {totals.get('learning_gaps', 0)} — جلسات تعلم موجّه: {totals.get('guided_sessions', 0)}.",
    ]
    return lines


def _tutor_page(tutor: dict, route) -> QWidget:
    """صفحة المعلّم الذكي: مسألة → جلسة تفاعلية خطوة بخطوة داخل محادثة LOKY."""
    holder = QWidget()
    holder.setObjectName("studyTutorPage")
    page_layout = QVBoxLayout(holder)
    status = QTextEdit()
    status.setObjectName("studySectionOutput")
    status.setReadOnly(True)
    status.setPlainText(_section_text("#المعلّم الذكي", _tutor_lines(tutor)))
    page_layout.addWidget(status)

    question_label = QLabel("مسألة جديدة (المعلّم يشرح خطوة واحدة في كل مرة):")
    question_input = QLineEdit()
    question_input.setObjectName("studyQuestionInput")
    question_input.setPlaceholderText("مثل: جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    page_layout.addWidget(question_label)
    page_layout.addWidget(question_input)

    answer_label = QLabel("إجابتك في الخطوة الحالية:")
    answer_input = QLineEdit()
    answer_input.setObjectName("studyAnswerInput")
    answer_input.setPlaceholderText("اكتب ناتجك أو إجابتك هنا")
    page_layout.addWidget(answer_label)
    page_layout.addWidget(answer_input)

    def start_session():
        question = question_input.text().strip()
        if not question:
            return
        route("درّسني: " + question)
        question_input.clear()

    def send_answer():
        answer = answer_input.text().strip()
        if not answer:
            return
        route("إجابة المعلّم: " + answer)
        answer_input.clear()

    buttons = QHBoxLayout()
    start_btn = QPushButton("ابدأ الجلسة")
    start_btn.setObjectName("tutorStart")
    start_btn.clicked.connect(lambda checked=False: start_session())
    answer_btn = QPushButton("أرسل الإجابة")
    answer_btn.setObjectName("tutorAnswer")
    answer_btn.clicked.connect(lambda checked=False: send_answer())
    hint_btn = QPushButton("تلميح المعلّم")
    hint_btn.setObjectName("tutorHint")
    hint_btn.clicked.connect(lambda checked=False: route("تلميح المعلّم"))
    reveal_btn = QPushButton("كشف الخطوة")
    reveal_btn.setObjectName("tutorReveal")
    reveal_btn.clicked.connect(lambda checked=False: route("كشف الخطوة"))
    for button in (start_btn, answer_btn, hint_btn, reveal_btn):
        buttons.addWidget(button)
    buttons.addStretch(1)
    page_layout.addLayout(buttons)

    note = QLabel("الجلسة بتتكمل في محادثة LOKY، ولو قفلت التطبيق ترجع تلاقي الجلسة محفوظة.")
    note.setWordWrap(True)
    page_layout.addWidget(note)
    return holder


def show_study_center():
    """يفتح نافذة مركز الدراسة فوق بيانات study_data المحلية الحالية."""
    from study_center import StudyCenter

    snapshot = StudyCenter(STUDY_SUITE).snapshot()
    dialog = QDialog(window)
    dialog.setObjectName("studyCenterDialog")
    dialog.setWindowTitle("مركز الدراسة — VEIO")
    dialog.setMinimumSize(620, 480)
    layout = QVBoxLayout(dialog)

    def route(command: str):
        if not str(command).strip():
            return
        message_input.setPlainText(str(command))
        dialog.accept()
        send_message()

    tabs = QTabWidget(dialog)
    tabs.setObjectName("studyCenterTabs")
    sections = [
        ("اليوم", _today_lines(snapshot["today"], snapshot.get("proactive")),
         [("توصيات دراستي", "توصيات دراستي"), ("راجع البطاقات المستحقة", "راجع بطاقاتي"),
          ("مهام خطة اليوم", "خطة اليوم"),
          ("حصاد اليوم", "حصاد اليوم")]),
        ("المقررات", _courses_lines(snapshot["courses"]),
         [("تقرير التقدم", "تقدمي الدراسي")]),
        ("البطاقات والامتحانات", _cards_exams_lines(snapshot),
         [("اختبار تكيفي حسب مستواي", "اختبار تكيفي 10 أسئلة"),
          ("امتحان تشخيصي", "اعمل اختبار تشخيصي"), ("امتحان سريع 5 أسئلة", "اعمل امتحان سريع 5 سؤال")]),
        ("الخطط التكيفية", _plans_lines(snapshot["plans"]),
         [("مهام خطة اليوم", "خطة اليوم"), ("تحديث الخطة حسب تقدمي", "حدّث خطتي")]),
        ("دفتر الأخطاء", _errors_lines(snapshot["error_notebook"]),
         [("تدريب على أخطائي", "دربني على أخطائي"), ("درس علاجي من أخطائي", "اعمل درس علاجي")]),
        ("خريطة الإتقان", _mastery_lines(snapshot["mastery_map"]),
         [("درس علاجي للأضعف", "اعمل درس علاجي"), ("تقييم مستوايا", "تقييم المستوايا")]),
        ("ملف المتعلم", _profile_lines(snapshot["learner_profile"]),
         [("تقييم مستوايا", "تقييم المستوايا"), ("تقرير التقدم", "تقدمي الدراسي")]),
        ("التقارير", _reports_lines(snapshot["reports"]),
         [("تقرير التقدم", "تقدمي الدراسي"), ("حصاد اليوم", "حصاد اليوم")]),
    ]
    for title, lines, actions in sections:
        page = _section_text(f"#{title}", lines)
        holder.setObjectName("studySectionPage")
        view = QTextEdit()
        view.setObjectName("studySectionOutput")
        view.setReadOnly(True)
        view.setPlainText(page)
        row = QHBoxLayout()
        row.addStretch(1)
        for label, command in actions:
            button = QPushButton(label)
            button.setObjectName("studyActionButton")
            button.clicked.connect(lambda checked=False, value=command: route(value))
            row.addWidget(button)
        page_layout = QVBoxLayout()
        page_layout.addWidget(view)
        page_layout.addLayout(row)
        holder = QWidget()
        holder.setLayout(page_layout)
        tabs.addTab(holder, title)

    tabs.addTab(_tutor_page(snapshot["tutor"], route), "المعلّم الذكي")
    layout.addWidget(tabs)

    next_action = None
    try:
        next_action = StudyCenter(STUDY_SUITE).next_action(snapshot)
    except Exception:
        next_action = None
    if next_action and next_action.get("command"):
        footer = QHBoxLayout()
        reason = QLabel(f"الخطوة التالية: {next_action.get('reason', '')}")
        reason.setObjectName("studyNextReason")
        reason.setWordWrap(True)
        go = QPushButton(next_action["command"])
        go.setObjectName("studyCenterNext")
        go.clicked.connect(lambda checked=False: route(next_action["command"]))
        footer.addWidget(reason, 1)
        footer.addWidget(go)
        layout.addLayout(footer)
    close_btn = QPushButton("إغلاق")
    close_btn.setObjectName("studyCloseButton")
    close_btn.clicked.connect(dialog.reject)
    layout.addWidget(close_btn, 0, Qt.AlignRight)
    dialog.exec()


__all__ = ["REQUIRED", "bind", "bound", "show_study_center"]
