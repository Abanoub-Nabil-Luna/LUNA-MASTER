# -*- coding: utf-8 -*-
"""واجهة الأنظمة الشخصية في VEIO.

تعرض خدمات Life OS والمدرب ومحاكي القرارات والخزنة المالية ومختبر الأفكار
وذكاء الوقت الموجودة بالفعل. لا تنشئ هذه الواجهة مخازن بديلة أو تتجاوز
موافقات الخصوصية؛ الخزنة المالية لا تُفتح إلا بطلب وموافقة صريحين.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def _json_object(raw: str, label: str) -> dict[str, float]:
    """Parse a user-authored JSON object of finite numeric values."""
    try:
        value = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label}: أدخل JSON صحيحًا.") from exc
    if not isinstance(value, dict) or not value:
        raise ValueError(f"{label}: المطلوب كائن غير فارغ.")
    cleaned: dict[str, float] = {}
    for key, number in value.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{label}: أسماء الحقول يجب أن تكون نصوصًا.")
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise ValueError(f"{label}: كل القيم يجب أن تكون أرقامًا.")
        cleaned[key.strip()] = float(number)
    return cleaned


def _csv_safe_text(value: Any) -> str:
    """Neutralize spreadsheet formula prefixes in exported user-controlled text."""
    text = str(value if value is not None else "")
    probe = text.lstrip(" \t\r\n")
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def _result_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, indent=2, default=str)


class PersonalSystemsCenter(QDialog):
    """مركز مرئي لخدمات الأنظمة الشخصية مع التعامل الآمن مع فشل كل خدمة."""

    def __init__(
        self,
        parent: QWidget | None,
        *,
        life_os: Any = None,
        personal_coach: Any = None,
        scenario_lab: Any = None,
        finance_vault: Any = None,
        idea_lab: Any = None,
        time_ledger: Any = None,
        day_plan: Callable[..., dict] | None = None,
    ) -> None:
        super().__init__(parent)
        self.life_os = life_os
        self.personal_coach = personal_coach
        self.scenario_lab = scenario_lab
        self.finance_vault = finance_vault
        self.idea_lab = idea_lab
        self.time_ledger = time_ledger
        self.day_plan = day_plan
        self._finance_unlocked = False
        self.setWindowTitle("VEIO — الأنظمة الشخصية")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(980, 760)
        self.setMinimumSize(760, 560)

        root = QVBoxLayout(self)
        intro = QLabel(
            "مساحة واحدة لإدارة أهدافك وروتينك ومهاراتك وقراراتك وأفكارك ووقتك. "
            "بياناتك الشخصية محلية؛ الخزنة المالية لها موافقة منفصلة وتشفير Windows."
        )
        intro.setWordWrap(True)
        intro.setObjectName("workspaceSubtitle")
        root.addWidget(intro)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self._build_life_tab()
        self._build_coach_tab()
        self._build_decisions_tab()
        self._build_finance_tab()
        self._build_ideas_tab()
        self._build_time_tab()

        footer = QHBoxLayout()
        footer.addStretch(1)
        close_button = QPushButton("إغلاق")
        close_button.clicked.connect(self.accept)
        footer.addWidget(close_button)
        root.addLayout(footer)

        self.refresh_all()

    def _tab(self, title: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        page.setLayoutDirection(Qt.RightToLeft)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        self.tabs.addTab(page, title)
        return page, layout

    @staticmethod
    def _output(layout: QVBoxLayout, *, minimum_height: int = 150) -> QTextBrowser:
        output = QTextBrowser()
        output.setOpenExternalLinks(False)
        output.setMinimumHeight(minimum_height)
        layout.addWidget(output, 1)
        return output

    def _button(self, label: str, callback: Callable[[], None]) -> QPushButton:
        button = QPushButton(label)
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(lambda _checked=False: self._dispatch(callback, label))
        return button

    def _dispatch(self, callback: Callable[[], None], title: str) -> None:
        try:
            callback()
        except Exception as exc:
            QMessageBox.warning(self, title, str(exc))

    @staticmethod
    def _form(layout: QVBoxLayout) -> QFormLayout:
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setFormAlignment(Qt.AlignTop)
        layout.addLayout(form)
        return form

    @staticmethod
    def _combo_add(combo: QComboBox, label: str, value: str) -> None:
        combo.addItem(label, userData=value)

    def _run(self, output: QTextBrowser, action: Callable[[], Any], title: str = "الأنظمة الشخصية") -> None:
        try:
            result = action()
            output.setPlainText(_result_text(result))
        except Exception as exc:
            output.setPlainText(f"تعذر تنفيذ العملية: {exc}")
            QMessageBox.warning(self, title, str(exc))

    def _service_state(self, service: Any, name: str) -> bool:
        if service is not None:
            return True
        page = self.tabs.currentWidget()
        if page is not None:
            label = QLabel(f"{name}: الخدمة غير متاحة في جلسة التشغيل الحالية.")
            label.setWordWrap(True)
            label.setObjectName("statusWarning")
            page.layout().addWidget(label)
        return False

    # Life OS — goals and daily routines
    def _build_life_tab(self) -> None:
        page, layout = self._tab("حياة OS")
        form = self._form(layout)
        self.goal_title = QLineEdit()
        self.goal_title.setPlaceholderText("مثال: إنهاء مشروع VEIO")
        self.goal_due = QLineEdit()
        self.goal_due.setPlaceholderText("اختياري: YYYY-MM-DD")
        self.goal_priority = QComboBox()
        for label, value in (("عادي", "normal"), ("مهم", "high"), ("منخفض", "low")):
            self._combo_add(self.goal_priority, label, value)
        form.addRow("الهدف", self.goal_title)
        form.addRow("التاريخ المستهدف", self.goal_due)
        form.addRow("الأولوية", self.goal_priority)
        self.goal_output = self._output(layout)
        row = QHBoxLayout()
        row.addWidget(self._button("إضافة هدف", self._add_goal))
        row.addWidget(self._button("تحديث الأهداف", self._refresh_goals))
        layout.addLayout(row)

        routine_form = self._form(layout)
        self.routine_title = QLineEdit()
        self.routine_title.setPlaceholderText("مثال: تمرين 30 دقيقة")
        self.routine_combo = QComboBox()
        routine_form.addRow("روتين جديد", self.routine_title)
        routine_form.addRow("الروتين", self.routine_combo)
        routine_row = QHBoxLayout()
        routine_row.addWidget(self._button("إضافة روتين", self._add_routine))
        routine_row.addWidget(self._button("تسجيل إنجاز اليوم", self._check_routine))
        routine_row.addWidget(self._button("تحديث الملخص", self._refresh_goals))
        layout.addLayout(routine_row)
        self.goal_combo = QComboBox()
        layout.addWidget(QLabel("الهدف النشط لإتمامه:"))
        layout.addWidget(self.goal_combo)
        layout.addWidget(self._button("وضع الهدف كمكتمل", self._complete_goal))
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "الأهداف اليومية والروتين والعادات.")

    def _add_goal(self) -> None:
        if not self._service_state(self.life_os, "حياة OS"):
            return
        result = self.life_os.add_goal(
            self.goal_title.text(),
            target_date=self.goal_due.text().strip() or None,
            priority=str(self.goal_priority.currentData()),
        )
        self.goal_title.clear()
        self.goal_due.clear()
        self._refresh_goals()
        self.goal_output.setPlainText(_result_text(result))

    def _add_routine(self) -> None:
        if not self._service_state(self.life_os, "حياة OS"):
            return
        result = self.life_os.add_routine(self.routine_title.text())
        self.routine_title.clear()
        self._refresh_goals()
        self.goal_output.setPlainText(_result_text(result))

    def _check_routine(self) -> None:
        if not self._service_state(self.life_os, "حياة OS"):
            return
        routine_id = self.routine_combo.currentData()
        if not routine_id:
            raise ValueError("أضف روتينًا أو اختر روتينًا أولًا.")
        self.life_os.check_routine(str(routine_id))
        streak = self.life_os.routine_streak(str(routine_id))
        self._refresh_goals()
        self.goal_output.setPlainText(f"تم تسجيل إنجاز الروتين. السلسلة الحالية: {streak} يوم.")

    def _complete_goal(self) -> None:
        if not self._service_state(self.life_os, "حياة OS"):
            return
        goal_id = self.goal_combo.currentData()
        if not goal_id:
            raise ValueError("لا يوجد هدف نشط لاختياره.")
        result = self.life_os.complete_goal(str(goal_id))
        self._refresh_goals()
        self.goal_output.setPlainText(_result_text(result))

    def _refresh_goals(self) -> None:
        if self.life_os is None:
            self.goal_output.setPlainText("خدمة حياة OS غير متاحة.")
            return
        try:
            self.goal_combo.clear()
            for goal in self.life_os.list_goals():
                self._combo_add(self.goal_combo, goal["title"], goal["id"])
            self.routine_combo.clear()
            for routine in self.life_os.list_routines():
                self._combo_add(self.routine_combo, routine["title"], routine["id"])
            self.goal_output.setPlainText(self.life_os.day_brief())
        except Exception as exc:
            self.goal_output.setPlainText(f"تعذر قراءة بيانات حياة OS: {exc}")

    # Personal coach — generic skills, including exercise and study skills
    def _build_coach_tab(self) -> None:
        page, layout = self._tab("المدرب الشخصي")
        form = self._form(layout)
        self.skill_name = QLineEdit()
        self.skill_name.setPlaceholderText("مثال: تمارين القوة أو الإنجليزية")
        self.skill_target = QSpinBox()
        self.skill_target.setRange(1, 7)
        self.skill_target.setValue(3)
        self.skill_combo = QComboBox()
        self.practice_minutes = QSpinBox()
        self.practice_minutes.setRange(1, 600)
        self.practice_minutes.setValue(30)
        self.practice_note = QLineEdit()
        self.practice_note.setPlaceholderText("ملاحظات اختيارية عن الجلسة")
        form.addRow("المهارة", self.skill_name)
        form.addRow("الجلسات المستهدفة أسبوعيًا", self.skill_target)
        form.addRow("المهارة المسجلة", self.skill_combo)
        form.addRow("مدة الجلسة بالدقائق", self.practice_minutes)
        form.addRow("ملاحظات", self.practice_note)
        row = QHBoxLayout()
        row.addWidget(self._button("إضافة مهارة", self._add_skill))
        row.addWidget(self._button("تسجيل جلسة", self._log_practice))
        row.addWidget(self._button("ربط بروتين يومي", self._attach_skill_routine))
        row.addWidget(self._button("تحديث التقرير", self._refresh_coach))
        layout.addLayout(row)
        self.coach_output = self._output(layout, minimum_height=230)
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "سجل التدريب والممارسة والتقدم الأسبوعي.")

    def _add_skill(self) -> None:
        if not self._service_state(self.personal_coach, "المدرب الشخصي"):
            return
        result = self.personal_coach.add_skill(
            self.skill_name.text(), weekly_target=self.skill_target.value()
        )
        self.skill_name.clear()
        self._refresh_coach()
        self.coach_output.setPlainText(_result_text(result))

    def _log_practice(self) -> None:
        if not self._service_state(self.personal_coach, "المدرب الشخصي"):
            return
        skill_id = self.skill_combo.currentData()
        if not skill_id:
            raise ValueError("أضف مهارة واخترها أولًا.")
        result = self.personal_coach.log_practice(
            str(skill_id), self.practice_minutes.value(), note=self.practice_note.text()
        )
        self.practice_note.clear()
        self._refresh_coach()
        self.coach_output.setPlainText(_result_text(result))

    def _attach_skill_routine(self) -> None:
        if not self._service_state(self.personal_coach, "المدرب الشخصي"):
            return
        skill_id = self.skill_combo.currentData()
        if not skill_id:
            raise ValueError("اختر مهارة أولًا.")
        result = self.personal_coach.attach_routine(str(skill_id))
        self._refresh_coach()
        self.coach_output.setPlainText(_result_text(result))

    def _refresh_coach(self) -> None:
        if self.personal_coach is None:
            self.coach_output.setPlainText("خدمة المدرب الشخصي غير متاحة.")
            return
        try:
            self.skill_combo.clear()
            for skill in self.personal_coach.list_skills():
                self._combo_add(self.skill_combo, skill["name"], skill["id"])
            self.coach_output.setPlainText(self.personal_coach.report_text())
        except Exception as exc:
            self.coach_output.setPlainText(f"تعذر قراءة سجل التدريب: {exc}")

    # Decision simulator
    def _build_decisions_tab(self) -> None:
        page, layout = self._tab("محاكي القرارات")
        form = self._form(layout)
        self.decision_title = QLineEdit()
        self.decision_criteria = QLineEdit('{"التكلفة": 1, "الجودة": 1}')
        self.decision_combo = QComboBox()
        self.scenario_name = QLineEdit()
        self.scenario_scores = QLineEdit('{"التكلفة": 5, "الجودة": 5}')
        self.scenario_notes = QLineEdit()
        form.addRow("القرار", self.decision_title)
        form.addRow("أوزان المعايير (JSON)", self.decision_criteria)
        form.addRow("القرار المحفوظ", self.decision_combo)
        form.addRow("اسم السيناريو", self.scenario_name)
        form.addRow("الدرجات من 0 إلى 10 (JSON)", self.scenario_scores)
        form.addRow("ملاحظات", self.scenario_notes)
        row = QHBoxLayout()
        row.addWidget(self._button("إنشاء قرار", self._create_decision))
        row.addWidget(self._button("إضافة سيناريو", self._add_scenario))
        row.addWidget(self._button("تقييم ومقارنة", self._evaluate_decision))
        row.addWidget(self._button("تحديث", self._refresh_decisions))
        layout.addLayout(row)
        self.decision_output = self._output(layout, minimum_height=260)
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "مقارنة البدائل بأوزان ودرجات يحددها المستخدم.")

    def _create_decision(self) -> None:
        if not self._service_state(self.scenario_lab, "محاكي القرارات"):
            return
        criteria = _json_object(self.decision_criteria.text(), "أوزان المعايير")
        result = self.scenario_lab.create_decision(self.decision_title.text(), criteria)
        self.decision_title.clear()
        self._refresh_decisions()
        self.decision_output.setPlainText(_result_text(result))

    def _add_scenario(self) -> None:
        if not self._service_state(self.scenario_lab, "محاكي القرارات"):
            return
        decision_id = self.decision_combo.currentData()
        if not decision_id:
            raise ValueError("أنشئ قرارًا واختره أولًا.")
        scores = _json_object(self.scenario_scores.text(), "درجات السيناريو")
        result = self.scenario_lab.add_scenario(
            str(decision_id), self.scenario_name.text(),
            scores=scores, notes=self.scenario_notes.text(),
        )
        self.scenario_name.clear()
        self.scenario_notes.clear()
        self.decision_output.setPlainText(_result_text(result))

    def _evaluate_decision(self) -> None:
        if not self._service_state(self.scenario_lab, "محاكي القرارات"):
            return
        decision_id = self.decision_combo.currentData()
        if not decision_id:
            raise ValueError("اختر قرارًا محفوظًا أولًا.")
        self.decision_output.setPlainText(self.scenario_lab.report_text(str(decision_id)))

    def _refresh_decisions(self) -> None:
        if self.scenario_lab is None:
            self.decision_output.setPlainText("محاكي القرارات غير متاح.")
            return
        try:
            self.decision_combo.clear()
            for decision in self.scenario_lab.list_decisions():
                label = f"{decision['title']} ({decision['scenarios']} سيناريو)"
                self._combo_add(self.decision_combo, label, decision["id"])
            self.decision_output.setPlainText("الأوزان والدرجات يحددها المستخدم؛ المحاكي لا يتخذ القرار نيابة عنه.")
        except Exception as exc:
            self.decision_output.setPlainText(f"تعذر قراءة القرارات المحفوظة: {exc}")

    # Finance vault — locked by default, consent is session-only
    def _build_finance_tab(self) -> None:
        page, layout = self._tab("الخزنة المالية")
        self.finance_page = page
        warning = QLabel(
            "الخزنة مقفولة افتراضيًا. فتحها يطلب موافقتك لهذه الجلسة، "
            "ويعتمد على Windows DPAPI للمستخدم الحالي. لا يوجد تخزين نصي احتياطي."
        )
        warning.setWordWrap(True)
        warning.setObjectName("statusWarning")
        layout.addWidget(warning)
        row = QHBoxLayout()
        self.finance_unlock_button = self._button("موافقة وفتح الخزنة", self._unlock_finance)
        self.finance_lock_button = self._button("قفل وسحب الموافقة", self._lock_finance)
        row.addWidget(self.finance_unlock_button)
        row.addWidget(self.finance_lock_button)
        layout.addLayout(row)

        form = self._form(layout)
        self.finance_kind = QComboBox()
        self._combo_add(self.finance_kind, "مصروف", "expense")
        self._combo_add(self.finance_kind, "دخل", "income")
        self.finance_amount = QDoubleSpinBox()
        self.finance_amount.setDecimals(2)
        self.finance_amount.setRange(0.01, 999999999999.99)
        self.finance_amount.setValue(100.0)
        self.finance_category = QLineEdit()
        self.finance_note = QLineEdit()
        self.finance_month = QLineEdit(datetime.now().strftime("%Y-%m"))
        self.finance_budget = QDoubleSpinBox()
        self.finance_budget.setDecimals(2)
        self.finance_budget.setRange(0.01, 999999999999.99)
        self.finance_budget.setValue(1000.0)
        form.addRow("نوع الحركة", self.finance_kind)
        form.addRow("المبلغ", self.finance_amount)
        form.addRow("الفئة", self.finance_category)
        form.addRow("ملاحظة", self.finance_note)
        form.addRow("الشهر (YYYY-MM)", self.finance_month)
        form.addRow("حد الميزانية للفئة", self.finance_budget)
        actions = QHBoxLayout()
        actions.addWidget(self._button("إضافة حركة", self._add_finance_transaction))
        actions.addWidget(self._button("حفظ الميزانية", self._set_finance_budget))
        actions.addWidget(self._button("تقرير الشهر", self._finance_report))
        actions.addWidget(self._button("تصدير CSV", self._export_finance_csv))
        layout.addLayout(actions)
        self.finance_output = self._output(layout, minimum_height=220)
        self._set_finance_controls(False)
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "الخزنة محلية ومشفرة ومقفولة حتى الموافقة.")

    def _set_finance_controls(self, enabled: bool) -> None:
        for widget in (
            self.finance_kind, self.finance_amount, self.finance_category,
            self.finance_note, self.finance_month, self.finance_budget,
        ):
            widget.setEnabled(enabled)
        for button in self.finance_page.findChildren(QPushButton):
            if button not in (self.finance_unlock_button, self.finance_lock_button):
                button.setEnabled(enabled)
        self.finance_unlock_button.setEnabled(not enabled)
        self.finance_lock_button.setEnabled(enabled)
        if not enabled:
            self.finance_output.clear()
            self.finance_output.setPlainText("الخزنة مقفولة — لم يتم تحميل بياناتها.")

    def _unlock_finance(self) -> None:
        if self.finance_vault is None:
            QMessageBox.warning(self, "الخزنة المالية", "الخدمة غير متاحة.")
            return
        answer = QMessageBox.warning(
            self,
            "موافقة فتح الخزنة",
            "ستُقرأ بياناتك المالية المشفرة في ذاكرة هذه الجلسة على جهاز Windows الحالي. "
            "لن تُرسل البيانات إلى الإنترنت. هل توافق على فتح الخزنة الآن؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            self.finance_vault.grant_consent()
            self._finance_unlocked = True
            self._set_finance_controls(True)
            self.finance_output.setPlainText("تم فتح الخزنة لهذه الجلسة فقط.")
        except Exception as exc:
            QMessageBox.warning(self, "تعذر فتح الخزنة", str(exc))
            self._set_finance_controls(False)

    def _lock_finance(self) -> None:
        if self.finance_vault is not None and self._finance_unlocked:
            self.finance_vault.revoke_consent()
        self._finance_unlocked = False
        self._set_finance_controls(False)

    def _require_finance(self) -> None:
        if not self._finance_unlocked or self.finance_vault is None:
            raise PermissionError("الخزنة مقفولة. وافق على فتحها أولًا.")

    def _add_finance_transaction(self) -> None:
        self._require_finance()
        result = self.finance_vault.add_transaction(
            self.finance_amount.value(),
            kind=str(self.finance_kind.currentData()),
            category=self.finance_category.text(),
            note=self.finance_note.text(),
        )
        self.finance_note.clear()
        self.finance_output.setPlainText(_result_text(result))

    def _set_finance_budget(self) -> None:
        self._require_finance()
        result = self.finance_vault.set_budget(
            self.finance_category.text(), self.finance_budget.value()
        )
        self.finance_output.setPlainText(_result_text(result))

    def _finance_report(self) -> None:
        self._require_finance()
        month = self.finance_month.text().strip()
        self.finance_output.setPlainText(self.finance_vault.report_text(month))

    def _export_finance_csv(self) -> None:
        self._require_finance()
        month = self.finance_month.text().strip()
        rows = self.finance_vault.list_transactions(month=month)
        path, _selected_filter = QFileDialog.getSaveFileName(
            self, "تصدير الحركات المالية", f"veio-finance-{month}.csv", "CSV (*.csv)"
        )
        if not path:
            return
        target = Path(path)
        if target.suffix.lower() != ".csv":
            target = target.with_suffix(".csv")
        fields = ("day", "kind", "category", "amount", "note", "id")
        with target.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for item in rows:
                row = {key: item.get(key, "") for key in fields}
                row["kind"] = _csv_safe_text(row["kind"])
                row["category"] = _csv_safe_text(row["category"])
                row["note"] = _csv_safe_text(row["note"])
                row["id"] = _csv_safe_text(row["id"])
                writer.writerow(row)
        self.finance_output.setPlainText(f"تم تصدير {len(rows)} حركة إلى: {target}")

    # Idea lab — local generation does not call a model unless one is injected
    def _build_ideas_tab(self) -> None:
        page, layout = self._tab("مختبر الأفكار")
        form = self._form(layout)
        self.idea_topic = QLineEdit()
        self.idea_topic.setPlaceholderText("الموضوع الذي تريد أفكارًا عنه")
        self.idea_combo = QComboBox()
        form.addRow("الموضوع", self.idea_topic)
        form.addRow("الفكرة المحفوظة", self.idea_combo)
        row = QHBoxLayout()
        row.addWidget(self._button("توليد أفكار محلية", self._generate_ideas))
        row.addWidget(self._button("تحديث القائمة", self._refresh_ideas))
        row.addWidget(self._button("اعتماد الفكرة", lambda: self._decide_idea("selected")))
        row.addWidget(self._button("رفض الفكرة", lambda: self._decide_idea("rejected")))
        layout.addLayout(row)
        self.ideas_output = self._output(layout, minimum_height=260)
        note = QLabel("التوليد المحلي لا يستدعي API. استخدام نموذج خارجي يتطلب ربطًا صريحًا مستقلًا.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "توليد أفكار متنوعة وحفظها ومراجعتها.")

    def _generate_ideas(self) -> None:
        if not self._service_state(self.idea_lab, "مختبر الأفكار"):
            return
        result = self.idea_lab.generate(self.idea_topic.text())
        self._refresh_ideas()
        self.ideas_output.setPlainText(
            f"تم حفظ {result['count']} فكرة. استدعاءات النموذج: {result['model_calls']}."
            f" أخطاء النموذج: {result['model_errors']}.\n\n"
            + "\n".join(
                f"• [{item['strategy']}] {item['text']}" for item in result["ideas"]
            )
        )

    def _decide_idea(self, decision: str) -> None:
        if not self._service_state(self.idea_lab, "مختبر الأفكار"):
            return
        idea_id = self.idea_combo.currentData()
        if idea_id is None:
            raise ValueError("ولّد فكرة أو اختر فكرة محفوظة أولًا.")
        result = self.idea_lab.decide(idea_id, decision)
        self._refresh_ideas()
        self.ideas_output.setPlainText(_result_text(result))

    def _refresh_ideas(self) -> None:
        if self.idea_lab is None:
            self.ideas_output.setPlainText("مختبر الأفكار غير متاح.")
            return
        try:
            self.idea_combo.clear()
            ideas = self.idea_lab.list_ideas(status="raw")
            for item in ideas:
                label = f"#{item['id']} — {item['topic']}: {item['text'][:70]}"
                self._combo_add(self.idea_combo, label, str(item["id"]))
            stats = self.idea_lab.stats()
            self.ideas_output.setPlainText(
                f"إجمالي الأفكار: {stats['total']} | المختارة: {stats['selected']} | "
                f"المولدة عبر نموذج: {stats['ideas_from_model']}"
            )
        except Exception as exc:
            self.ideas_output.setPlainText(f"تعذر قراءة سجل الأفكار: {exc}")

    # Time intelligence — local focus sessions and plans from active Life OS goals
    def _build_time_tab(self) -> None:
        page, layout = self._tab("إدارة الوقت")
        form = self._form(layout)
        self.focus_label = QLineEdit()
        self.focus_label.setPlaceholderText("موضوع جلسة التركيز")
        self.focus_minutes = QSpinBox()
        self.focus_minutes.setRange(1, 1440)
        self.focus_minutes.setValue(25)
        form.addRow("الجلسة", self.focus_label)
        form.addRow("المدة بالدقائق", self.focus_minutes)
        row = QHBoxLayout()
        row.addWidget(self._button("تسجيل جلسة", self._add_focus_session))
        row.addWidget(self._button("التقرير الأسبوعي", self._refresh_time))
        row.addWidget(self._button("خطة اليوم من الأهداف", self._plan_day))
        layout.addLayout(row)
        self.time_output = self._output(layout, minimum_height=260)
        self.tabs.setTabToolTip(self.tabs.indexOf(page), "جلسات التركيز وخطة اليوم والمواعيد.")

    def _add_focus_session(self) -> None:
        if not self._service_state(self.time_ledger, "إدارة الوقت"):
            return
        result = self.time_ledger.add_session(
            self.focus_minutes.value(), self.focus_label.text() or "تركيز"
        )
        self.focus_label.clear()
        self._refresh_time()
        self.time_output.setPlainText(_result_text(result))

    def _refresh_time(self) -> None:
        if self.time_ledger is None:
            self.time_output.setPlainText("سجل جلسات التركيز غير متاح.")
            return
        try:
            self.time_output.setPlainText(self.time_ledger.report_text())
        except Exception as exc:
            self.time_output.setPlainText(f"تعذر قراءة سجل الوقت: {exc}")

    def _plan_day(self) -> None:
        if self.day_plan is None or self.life_os is None:
            raise RuntimeError("مخطط اليوم أو حياة OS غير متاح.")
        now = datetime.now().astimezone()
        offset = now.strftime("%z")
        tasks = []
        for goal in self.life_os.list_goals():
            due = goal.get("target_date")
            if due:
                due = f"{due}T23:59:59{offset}"
            tasks.append({"content": goal["title"], "due": due, "done": False})
        result = self.day_plan(now, tasks)
        self.time_output.setPlainText(_result_text(result))

    def refresh_all(self) -> None:
        self._refresh_goals()
        self._refresh_coach()
        self._refresh_decisions()
        self._refresh_ideas()
        self._refresh_time()
        if self.finance_vault is not None:
            self._set_finance_controls(False)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API
        self._lock_finance()
        super().closeEvent(event)


def open_personal_systems_center(
    parent: QWidget | None = None,
    *,
    life_os: Any = None,
    personal_coach: Any = None,
    scenario_lab: Any = None,
    finance_vault: Any = None,
    idea_lab: Any = None,
    time_ledger: Any = None,
    day_plan: Callable[..., dict] | None = None,
) -> int:
    """Open the center modally and always revoke finance consent on exit."""
    dialog = PersonalSystemsCenter(
        parent,
        life_os=life_os,
        personal_coach=personal_coach,
        scenario_lab=scenario_lab,
        finance_vault=finance_vault,
        idea_lab=idea_lab,
        time_ledger=time_ledger,
        day_plan=day_plan,
    )
    try:
        return dialog.exec()
    finally:
        dialog._lock_finance()
