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
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton,
                               QTabWidget, QTextEdit, QVBoxLayout, QWidget)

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


def _today_lines(today: dict) -> list[str]:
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
        lines.append(f"{mark} {topic['topic']}: {topic['mastery']}% من {topic['attempts']} محاولة مستقلة{suffix}")
    return lines


def show_study_center():
    """يفتح نافذة مركز الدراسة فوق بيانات study_data المحلية الحالية."""
    from study_center import StudyCenter

    snapshot = StudyCenter(STUDY_SUITE).snapshot()
    dialog = QDialog(window)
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
    sections = [
        ("اليوم", _today_lines(snapshot["today"]),
         [("راجع البطاقات المستحقة", "راجع بطاقاتي"), ("مهام خطة اليوم", "خطة اليوم"),
          ("حصاد اليوم", "حصاد اليوم")]),
        ("المقررات", _courses_lines(snapshot["courses"]),
         [("تقرير التقدم", "تقدمي الدراسي")]),
        ("البطاقات والامتحانات", _cards_exams_lines(snapshot),
         [("امتحان تشخيصي", "اعمل اختبار تشخيصي"), ("امتحان سريع 5 أسئلة", "اعمل امتحان سريع 5 سؤال")]),
        ("دفتر الأخطاء", _errors_lines(snapshot["error_notebook"]),
         [("درس علاجي من أخطائي", "اعمل درس علاجي")]),
        ("خريطة الإتقان", _mastery_lines(snapshot["mastery_map"]),
         [("درس علاجي للأضعف", "اعمل درس علاجي"), ("تقييم مستوايا", "تقييم المستوايا")]),
    ]
    for title, lines, actions in sections:
        page = _section_text(f"#{title}", lines)
        view = QTextEdit()
        view.setReadOnly(True)
        view.setPlainText(page)
        row = QHBoxLayout()
        row.addStretch(1)
        for label, command in actions:
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, value=command: route(value))
            row.addWidget(button)
        page_layout = QVBoxLayout()
        page_layout.addWidget(view)
        page_layout.addLayout(row)
        holder = QWidget()
        holder.setLayout(page_layout)
        tabs.addTab(holder, title)
    layout.addWidget(tabs)

    next_action = None
    try:
        next_action = StudyCenter(STUDY_SUITE).next_action(snapshot)
    except Exception:
        next_action = None
    if next_action and next_action.get("command"):
        footer = QHBoxLayout()
        reason = QLabel(f"الخطوة التالية: {next_action.get('reason', '')}")
        reason.setWordWrap(True)
        go = QPushButton(next_action["command"])
        go.setObjectName("studyCenterNext")
        go.clicked.connect(lambda checked=False: route(next_action["command"]))
        footer.addWidget(reason, 1)
        footer.addWidget(go)
        layout.addLayout(footer)
    close_btn = QPushButton("إغلاق")
    close_btn.clicked.connect(dialog.reject)
    layout.addWidget(close_btn, 0, Qt.AlignRight)
    dialog.exec()


__all__ = ["REQUIRED", "bind", "bound", "show_study_center"]
