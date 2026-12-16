# -*- coding: utf-8 -*-
"""منشئ سير العمل المرئي (النظام 18 — workflow_builder).

طبقة الواجهة فوق القلب المنطقي الخالص AutomationPlanner.build_and_preview
(LOKY-067): بناء خطوات بفعل مسموح ومعاملات، مشغّل يدوي/حدث/مجدول، ثم
«معاينة قبل التنفيذ» عبر build_and_preview — والحفظ قرار صريح عبر create_plan.
لا تنفيذ هنا: التشغيل بقي في محرك الأتمتة (dry-run متاح بعد الحفظ).
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, Iterable, List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from modules.ui.i18n import active_language, translate_text
from loky_automation_planner import (AutomationPlan, AutomationStep,
                                     TRIGGER_EVENT, TRIGGER_MANUAL, TRIGGER_SCHEDULE)


def _tr(value: str) -> str:
    return translate_text(value, active_language())


def _translate_planner_error(value: Any) -> str:
    """Translate known planner validation templates without rewriting IDs/actions."""
    text = str(value or "")
    if text.startswith("خطة غير صالحة: "):
        rest = text[len("خطة غير صالحة: "):]
        parts = [_translate_planner_error(part.strip()) for part in rest.split("؛ ")]
        separator = "; " if active_language() == "en" else "؛ "
        return _tr("خطة غير صالحة: ") + separator.join(parts)
    patterns = (
        (r"^الخطوة (.+?) تشير لخطوة غير موجودة: (.+)$",
         lambda m: _tr("الخطوة ") + m.group(1) + _tr(" تشير لخطوة غير موجودة: ") + m.group(2)),
        (r"^الخطوة (.+?) يجب أن تكون كائنًا\.$",
         lambda m: _tr("الخطوة ") + m.group(1) + _tr(" يجب أن تكون كائنًا.")),
        (r"^معاملات الخطوة (.+?) يجب أن تكون نصية\.$",
         lambda m: _tr("معاملات الخطوة ") + m.group(1) + _tr(" يجب أن تكون نصية.")),
    )
    for pattern, render in patterns:
        match = re.fullmatch(pattern, text)
        if match:
            return render(match)
    return _tr(text)


TRIGGER_LABELS = [
    (TRIGGER_MANUAL, 'يدوي — يُشغَّل بأمر المستخدم'),
    (TRIGGER_EVENT, 'حدث — يتطلب اسم الحدث'),
    (TRIGGER_SCHEDULE, 'مجدول — وفق جدول محدد'),
]


def build_workflow_spec(plan_id: str, name: str, trigger: str,
                        event_name: str | None,
                        steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """يبني مواصفة الخطة: الفراغ في next_step يعني ربطًا تلقائيًا بالترتيب."""
    chained: List[Dict[str, Any]] = []
    for idx, raw in enumerate(steps):
        step = dict(raw or {})
        nxt = step.get("next_step")
        if not nxt:  # غير محدد أو فارغ → ربط تلقائي: كل خطوة تتبع التالية
            step["next_step"] = (str(steps[idx + 1].get("step_id") or "")
                                 if idx < len(steps) - 1 else None)
        chained.append(step)
    spec: Dict[str, Any] = {
        "plan_id": str(plan_id or "").strip(),
        "name": str(name or "").strip(),
        "trigger": str(trigger or TRIGGER_MANUAL),
        "steps": chained,
    }
    if event_name:
        spec["event_name"] = str(event_name).strip()
    return spec


def format_preview(result: Any) -> str:
    """نص معاينة من مخرجات build_and_preview — أخطاء صريحة أو تسلسل الخطوات."""
    if not isinstance(result, dict):
        return _tr('لا نتيجة معاينة.')
    if not result.get("ok"):
        errors = result.get("errors") or ["خطأ غير معروف."]
        return _tr('❌ فشل التحقق:\n') + '\n'.join('- ' + _translate_planner_error(e) for e in errors)
    trigger_value = str(result.get("trigger", "manual"))
    trigger_label = next((label for value, label in TRIGGER_LABELS if value == trigger_value), trigger_value)
    header = (_tr("المشغّل: ") + _tr(trigger_label)
              + _tr(" — الخطة: ") + str(result.get("name", "?")))
    lines = [header]
    for idx, entry in enumerate(result.get("preview") or [], 1):
        params = entry.get("params") if isinstance(entry, dict) else None
        params_text = ' ' + json.dumps(params, ensure_ascii=False, sort_keys=True) if params else ''
        lines.append(str(idx) + ". [" + str(entry.get("step")) + "] "
                     + str(entry.get("action")) + params_text)
    if len(lines) == 1:
        lines.append(_tr('(لا خطوات)'))
    return '\n'.join(lines)


class WorkflowBuilderPanel(QWidget):
    """لوحة منشئ سير العمل: خطوات + مشغّل + معاينة + حفظ صريح."""

    def __init__(self, planner, allowed_actions: Iterable[str], parent=None):
        super().__init__(parent)
        self._planner = planner
        self._allowed = [str(a) for a in (allowed_actions or [])]
        self._last_result: Dict[str, Any] = {}
        self._last_spec: Dict[str, Any] = {}
        self._build_ui()
        self._refresh_next_combo()

    # ----- بناء الواجهة ------------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(6)
        self.name_edit = QLineEdit(); self.name_edit.setObjectName('wfName')
        self.name_edit.setPlaceholderText(_tr('اسم الخطة (مطلوب)'))
        self.plan_id_edit = QLineEdit(); self.plan_id_edit.setObjectName('wfPlanId')
        self.plan_id_edit.setPlaceholderText(_tr('معرّف فريد — يُولَّد تلقائيًا لو تُرك فارغًا'))
        self.trigger_combo = QComboBox(); self.trigger_combo.setObjectName('wfTriggerCombo')
        for value, label in TRIGGER_LABELS:
            self.trigger_combo.addItem(_tr(label), value)
        self.event_name_edit = QLineEdit(); self.event_name_edit.setObjectName('wfEventName')
        self.event_name_edit.setPlaceholderText(_tr('اسم الحدث (لمشغّل الحدث)'))
        self.event_name_edit.setEnabled(False)
        self.trigger_combo.currentIndexChanged.connect(
            lambda _i: self.event_name_edit.setEnabled(self.current_trigger() == TRIGGER_EVENT))
        form.addRow(_tr('الاسم'), self.name_edit)
        form.addRow(_tr('المعرّف'), self.plan_id_edit)
        form.addRow(_tr('المشغّل'), self.trigger_combo)
        form.addRow(_tr('اسم الحدث'), self.event_name_edit)
        root.addLayout(form)

        body = QHBoxLayout()
        body.setSpacing(10)

        steps_col = QVBoxLayout(); steps_col.addWidget(QLabel(_tr('الخطوات (الترتيب = التسلسل الافتراضي)')))
        self.steps_list = QListWidget(); self.steps_list.setObjectName('wfStepsList')
        self.steps_list.currentRowChanged.connect(self._load_editor)
        steps_col.addWidget(self.steps_list, 1)
        btns = QHBoxLayout()
        self.add_button = QPushButton(_tr('＋ إضافة')); self.add_button.setObjectName('wfAddStep')
        self.remove_button = QPushButton(_tr('− حذف')); self.remove_button.setObjectName('wfRemoveStep')
        self.up_button = QPushButton('↑'); self.up_button.setObjectName('wfMoveUp')
        self.down_button = QPushButton('↓'); self.down_button.setObjectName('wfMoveDown')
        for b in (self.add_button, self.remove_button, self.up_button, self.down_button):
            btns.addWidget(b)
        steps_col.addLayout(btns)
        body.addLayout(steps_col, 1)

        editor_col = QVBoxLayout(); editor_col.addWidget(QLabel(_tr('محرر الخطوة')))
        self.step_id_edit = QLineEdit(); self.step_id_edit.setObjectName('wfStepId')
        self.action_combo = QComboBox(); self.action_combo.setObjectName('wfActionCombo')
        for action in self._allowed:
            self.action_combo.addItem(action, action)
        self.params_edit = QPlainTextEdit(); self.params_edit.setObjectName('wfParamsEdit')
        self.params_edit.setPlaceholderText(_tr('معاملات JSON: {"name": "قيمة"}'))
        self.params_edit.setMaximumHeight(110)
        self.next_combo = QComboBox(); self.next_combo.setObjectName('wfNextCombo')
        self.apply_button = QPushButton(_tr('✔ تحديث الخطوة المحددة')); self.apply_button.setObjectName('wfApplyStep')
        editor_col.addWidget(QLabel(_tr('المعرّف'))); editor_col.addWidget(self.step_id_edit)
        editor_col.addWidget(QLabel(_tr('الفعل المسموح'))); editor_col.addWidget(self.action_combo)
        editor_col.addWidget(QLabel(_tr('المعاملات (JSON)'))); editor_col.addWidget(self.params_edit)
        editor_col.addWidget(QLabel(_tr('الخطوة التالية'))); editor_col.addWidget(self.next_combo)
        editor_col.addWidget(self.apply_button)
        editor_col.addStretch(1)
        body.addLayout(editor_col, 1)
        root.addLayout(body, 1)

        actions_row = QHBoxLayout()
        self.preview_button = QPushButton(_tr('▶ معاينة قبل التنفيذ')); self.preview_button.setObjectName('wfPreviewButton')
        self.save_button = QPushButton(_tr('💾 حفظ الخطة')); self.save_button.setObjectName('wfSaveButton')
        self.save_button.setEnabled(False)
        self.dry_run_button = QPushButton(_tr('تشغيل تجريبي (dry-run)')); self.dry_run_button.setObjectName('wfDryRunButton')
        self.dry_run_button.setEnabled(False)
        for w in (self.preview_button, self.save_button, self.dry_run_button):
            actions_row.addWidget(w)
        actions_row.addStretch(1)
        root.addLayout(actions_row)

        self.preview_text = QPlainTextEdit(); self.preview_text.setObjectName('wfPreviewText')
        self.preview_text.setReadOnly(True)
        self.preview_text.setPlaceholderText(_tr('اضغط «معاينة» لعرض تسلسل الخطوات قبل أي تنفيذ.'))
        root.addWidget(self.preview_text, 1)

        self.status_label = QLabel(_tr('جاهز — ابنِ الخطوات ثم عاين قبل الحفظ.'))
        self.status_label.setObjectName('wfStatusLabel'); self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        self.add_button.clicked.connect(lambda: self.add_step())
        self.remove_button.clicked.connect(self.remove_step)
        self.up_button.clicked.connect(lambda: self.move_step(-1))
        self.down_button.clicked.connect(lambda: self.move_step(1))
        self.apply_button.clicked.connect(self.apply_step)
        self.preview_button.clicked.connect(self.preview)
        self.save_button.clicked.connect(self.save)
        self.dry_run_button.clicked.connect(self.dry_run)

    # ----- إدارة الخطوات ------------------------------------------------------
    def _item_text(self, step: Dict[str, Any]) -> str:
        params = step.get("params") or {}
        text = (str(step.get("step_id", "?")) + " — " + str(step.get("action", "?"))
                + " (" + str(len(params)) + _tr(" معامل)"))
        nxt = step.get("next_step")
        if nxt:
            text += " → " + str(nxt)
        return text

    def _refresh_next_combo(self, selected_next: str | None = None) -> None:
        self.next_combo.blockSignals(True)
        self.next_combo.clear()
        self.next_combo.addItem(_tr('— تلقائي: الخطوة التالية بالترتيب —'), '')
        for i in range(self.steps_list.count()):
            data = self.steps_list.item(i).data(Qt.UserRole) or {}
            sid = str(data.get("step_id") or "")
            if sid:
                self.next_combo.addItem(sid, sid)
        if selected_next:
            idx = self.next_combo.findData(str(selected_next))
            if idx >= 0:
                self.next_combo.setCurrentIndex(idx)
        self.next_combo.blockSignals(False)

    def _load_editor(self, row: int) -> None:
        item = self.steps_list.item(row) if row >= 0 else None
        step = item.data(Qt.UserRole) if item is not None else None
        if not isinstance(step, dict):
            self.step_id_edit.clear(); self.params_edit.setPlainText('{}')
            self._refresh_next_combo()
            return
        self.step_id_edit.setText(str(step.get("step_id") or ""))
        idx = self.action_combo.findData(str(step.get("action") or ""))
        self.action_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.params_edit.setPlainText(json.dumps(dict(step.get("params") or {}),
                                                 ensure_ascii=False, indent=2, sort_keys=True))
        self._refresh_next_combo(str(step.get("next_step") or ""))

    def add_step(self, step: Dict[str, Any] | None = None) -> Dict[str, Any]:
        n = self.steps_list.count() + 1
        base = dict(step) if isinstance(step, dict) else {}
        new_step = {
            "step_id": str(base.get("step_id") or f"step_{n}"),
            "action": str(base.get("action") or (self._allowed[0] if self._allowed else "")),
            "params": dict(base.get("params") or {}),
            "next_step": base.get("next_step", ""),
        }
        item = QListWidgetItem(self._item_text(new_step))
        item.setData(Qt.UserRole, new_step)
        self.steps_list.addItem(item)
        self.steps_list.setCurrentRow(self.steps_list.count() - 1)
        self._refresh_next_combo()
        self.status_label.setText(_tr("أُضيفت الخطوة «") + str(new_step["step_id"]) + _tr("» — عدّلها ثم اضغط تحديث."))
        return new_step

    def apply_step(self) -> bool:
        row = self.steps_list.currentRow()
        item = self.steps_list.item(row) if row >= 0 else None
        if item is None:
            self.status_label.setText(_tr('اختر خطوة من القائمة أولًا.'))
            return False
        step = dict(item.data(Qt.UserRole) or {})
        sid = self.step_id_edit.text().strip()
        if not sid:
            self.status_label.setText(_tr('معرّف الخطوة مطلوب.'))
            return False
        action = self.action_combo.currentData()
        if not action:
            self.status_label.setText(_tr('اختر فعلًا مسموحًا.'))
            return False
        try:
            params = json.loads(self.params_edit.toPlainText() or '{}')
        except (ValueError, TypeError):
            self.status_label.setText(_tr('المعاملات ليست JSON صالحًا — مثال: {"name": "قيمة"}.'))
            return False
        if not isinstance(params, dict):
            self.status_label.setText(_tr('المعاملات يجب أن تكون كائن JSON ({}).'))
            return False
        step.update({"step_id": sid, "action": str(action), "params": params,
                     "next_step": (self.next_combo.currentData() or "")})
        item.setData(Qt.UserRole, step)
        item.setText(self._item_text(step))
        self._refresh_next_combo()
        self.status_label.setText(_tr('حُدّثت الخطوة «') + sid + _tr('» — عاين قبل الحفظ.'))
        return True

    def remove_step(self) -> None:
        row = self.steps_list.currentRow()
        if row < 0:
            self.status_label.setText(_tr('لا خطوة محددة للحذف.'))
            return
        item = self.steps_list.takeItem(row)
        sid = ""
        if item is not None:
            data = item.data(Qt.UserRole) or {}
            sid = str(data.get("step_id") or "")
        self._refresh_next_combo()
        self.status_label.setText(_tr("حُذفت الخطوة «") + sid + _tr("».") if sid else _tr("حُذفت الخطوة."))

    def move_step(self, delta: int) -> None:
        row = self.steps_list.currentRow()
        other = row + delta
        if row < 0 or other < 0 or other >= self.steps_list.count():
            return
        a = self.steps_list.item(row)
        b = self.steps_list.item(other)
        da = a.data(Qt.UserRole)
        db = b.data(Qt.UserRole)
        a.setData(Qt.UserRole, db); b.setData(Qt.UserRole, da)
        a.setText(self._item_text(db)); b.setText(self._item_text(da))
        self.steps_list.setCurrentRow(other)

    # ----- التجميع والمعاينة والحفظ --------------------------------------------
    def current_trigger(self) -> str:
        data = self.trigger_combo.currentData()
        return str(data) if data else TRIGGER_MANUAL

    def collect_steps(self) -> List[Dict[str, Any]]:
        return [dict(self.steps_list.item(i).data(Qt.UserRole) or {})
                for i in range(self.steps_list.count())]

    def collect_spec(self) -> Dict[str, Any]:
        plan_id = self.plan_id_edit.text().strip() or f"wf_{datetime.now():%Y%m%d_%H%M%S}"
        event_name = self.event_name_edit.text().strip() if self.current_trigger() == TRIGGER_EVENT else ""
        return build_workflow_spec(plan_id, self.name_edit.text(), self.current_trigger(),
                                   event_name, self.collect_steps())

    def preview(self) -> Dict[str, Any]:
        spec = self.collect_spec()
        result = self._planner.build_and_preview(spec)
        self._last_result = result if isinstance(result, dict) else {}
        self._last_spec = spec if self._last_result.get("ok") else {}
        self.preview_text.setPlainText(format_preview(result))
        ok = bool(self._last_result.get("ok"))
        self.save_button.setEnabled(ok)
        self.status_label.setText(
            _tr('✅ المعاينة جاهزة — راجع التسلسل ثم احفظ إن كان مطابقًا لقصدك.') if ok
            else _tr('❌ فشل التحقق — صحّح الأخطاء الظاهرة ثم أعد المعاينة.'))
        return self._last_result

    def save(self) -> str:
        spec = self._last_spec
        if not self._last_result.get("ok") or not isinstance(spec, dict):
            self.status_label.setText(_tr('عاين الخطة بنجاح أولًا — الحفظ لا يتم بدون معاينة سليمة.'))
            return ''
        steps = [AutomationStep(step_id=str(s.get("step_id")), action=str(s.get("action")),
                                params=dict(s.get("params") or {}),
                                next_step=(str(s.get("next_step")) if s.get("next_step") else None))
                 for s in (spec.get("steps") or [])]
        plan = AutomationPlan(plan_id=str(spec.get("plan_id")), name=str(spec.get("name")),
                              trigger=str(spec.get("trigger") or TRIGGER_MANUAL),
                              event_name=(str(spec["event_name"]) if spec.get("event_name") else None),
                              steps=steps)
        try:
            self._planner.create_plan(plan)
        except Exception as exc:
            self.status_label.setText(_tr("تعذّر حفظ الخطة: ") + _translate_planner_error(exc))
            return ''
        self.dry_run_button.setEnabled(True)
        self.save_button.setEnabled(False)
        self.status_label.setText(_tr("✅ حُفظت الخطة «") + str(plan.plan_id) + _tr("» — التشغيل عبر محرك الأتمتة (dry-run متاح)."))
        return str(plan.plan_id)

    def dry_run(self) -> list:
        plan_id = str(self._last_result.get("plan_id") or "")
        if not plan_id:
            self.status_label.setText(_tr('احفظ الخطة أولًا ثم شغّل التجربة الجافة.'))
            return []
        try:
            seq = self._planner.dry_run(plan_id)
        except Exception as exc:
            self.status_label.setText(_tr("تعذّر dry-run: ") + _translate_planner_error(exc))
            return []
        self.preview_text.setPlainText(format_preview({
            "ok": True, "name": self._last_result.get("name"),
            "trigger": self._last_result.get("trigger"), "preview": seq}))
        self.status_label.setText(_tr('تشغيل تجريبي: نفس التسلسل بلا تنفيذ فعلي.'))
        return list(seq or [])


class WorkflowBuilderDialog(QDialog):
    def __init__(self, planner, allowed_actions, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_tr('منشئ سير العمل المرئي — معاينة قبل التنفيذ'))
        self.setMinimumSize(780, 600)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.panel = WorkflowBuilderPanel(planner, allowed_actions, self)
        lay.addWidget(self.panel)


def open_workflow_builder_dialog(planner, allowed_actions, parent=None) -> WorkflowBuilderDialog:
    """يفتح الحوار بنمط modal ويعيده بعد إغلاقه — لا يُستخدم في الاختبارات الآلية."""
    dlg = WorkflowBuilderDialog(planner, allowed_actions, parent)
    dlg.exec()
    return dlg


def _run() -> int:
    """فحص ذاتي offscreen فوق AutomationPlanner حقيقي بأفعال مزيفة بلا تنفيذ."""
    import os
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication
    from loky_automation_planner import AutomationPlanner
    app = QApplication.instance() or QApplication([])
    def log_action(params):
        return "سجّل: " + str(params.get("msg", "-"))
    planner = AutomationPlanner({"log": log_action})
    panel = WorkflowBuilderPanel(planner, ['log'])
    panel.name_edit.setText('تنظيف تجريبي')
    panel.plan_id_edit.setText('wf_selfcheck')
    panel.add_step({'step_id': 's1', 'action': 'log', 'params': {'msg': 'أولى'}})
    panel.add_step({'step_id': 's2', 'action': 'log', 'params': {'msg': 'ثانية'}})
    result = panel.preview()
    ok_text = panel.preview_text.toPlainText()
    saved_id = panel.save()
    seq = panel.dry_run()
    checks = {
        'preview_ok': result.get('ok') is True,
        'preview_lists_steps': 's1' in ok_text and 'log' in ok_text,
        'saved': saved_id == 'wf_selfcheck' and 'wf_selfcheck' in planner.list_plans(),
        'dry_run_steps': isinstance(seq, list) and len(seq) == 2,
        'chained': panel.collect_spec()['steps'][0].get('next_step') == 's2',
    }
    print('workflow_builder self-check:', checks)
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    raise SystemExit(_run())