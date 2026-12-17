"""محاكي القرار (النظام 39): لوحة عرض على Windows فوق ScenarioLab.

قرارات بمعايير موزونة وسيناريوهات بدرجات المالك (0-10)؛ التقييم ترتيب
صادق بمتوسط موزون يصرّح بمنهجه ولا يحسم نيابة عن المستخدم، وتقييم
المخاطر يُستعار من الإدراك (predict_risks) ويُعلن إن لم يتوفر. هذه
اللوحة تعمل على نفس الخدمة الموصولة بالمحادثة عبر أدوات
decision_simulator_* في agent_tools — بلا مخزن ثانٍ وبلا شبكة.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)


def parse_pairs_text(text: str, *, scores: bool = False) -> dict[str, float]:
    """يحلّل نص «معيار:قيمة، معيار:قيمة» إلى قاموس أرقام؛ أي خلل يُرفض صراحة."""
    result: dict[str, float] = {}
    for chunk in str(text or '').split(','):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ':' not in chunk:
            raise ValueError('كل عنصر يجب أن يكون بصيغة معيار:قيمة — ' + chunk)
        key, _sep, raw = chunk.rpartition(':')
        key = key.strip().strip('\"').strip("'")
        raw = raw.strip()
        if not key or not raw:
            raise ValueError('زوج ناقص: ' + chunk)
        value = float(raw)
        if scores and not (0.0 <= value <= 10.0):
            raise ValueError('درجة السيناريو بين 0 و 10: ' + key)
        if not scores and value < 0.0:
            raise ValueError('وزن المعيار لا يكون سالبًا: ' + key)
        result[key] = value
    if not result:
        raise ValueError('أدخل عنصرًا واحدًا على الأقل بصيغة معيار:قيمة')
    return result


def format_ranking(result: dict[str, Any]) -> str:
    """نص عربي لتقرير التقييم: الترتيب + المنهج المصرَّح + الأفضل حاليًا."""
    lines = ['مُحاكي القرار — ' + str(result.get('title', ''))]
    lines.append('المنهج: ' + str(result.get('method_ar', '')))
    ranking = result.get('ranking') or []
    for i, item in enumerate(ranking, start=1):
        line = str(i) + '. ' + str(item.get('name', '')) + ': ' + str(item.get('weighted_score', ''))
        if not item.get('risk_assessment_available', False):
            line += ' — لم تتوفر مراجعة مخاطر لهذا البديل'
        elif item.get('risks'):
            line += ' — مخاطر: ' + '؛ '.join(str(r) for r in item['risks'])
        else:
            line += ' — لم يرصد فحص المخاطر المعلن عناصر'
        lines.append(line)
    lines.append('الأفضل حاليًا: ' + str(result.get('leader', '')) + ' (القرار النهائي للمالك)')
    return '\n'.join(lines)


class DecisionSimulatorPanel(QWidget):
    """لوحة القرارات والسيناريوهات والتقييم — كل فشل يظهر في شريط الحالة."""

    def __init__(self, lab: Any, parent: Any = None) -> None:
        super().__init__(parent)
        self._lab = lab
        root = QVBoxLayout(self)
        self.setObjectName('decisionSimulatorPanel')
        title = QLabel('محاكي القرار — الأوزان والدرجات منك أنت؛ الترتيب مُصرَّح بمنهجه ولا يحسم نيابة عنك.')
        title.setObjectName('decisionSimulatorTitle')
        title.setWordWrap(True)
        root.addWidget(title)

        root.addWidget(QLabel('القرارات المحفوظة:'))
        list_row = QHBoxLayout()
        self.decisions_list = QListWidget()
        self.decisions_list.setObjectName('decisionSimulatorDecisions')
        list_row.addWidget(self.decisions_list, 1)
        refresh_button = QPushButton('تحديث')
        list_row.addWidget(refresh_button)
        root.addLayout(list_row)

        root.addWidget(QLabel('قرار جديد — العنوان ثم المعايير الموزونة (معيار:وزن، مفصولة بفواصل):'))
        self.title_box = QLineEdit()
        self.title_box.setPlaceholderText('عنوان القرار')
        root.addWidget(self.title_box)
        self.criteria_box = QLineEdit()
        self.criteria_box.setPlaceholderText('مثال: التكلفة:0.4, الوقت:0.3, الجودة:0.3')
        root.addWidget(self.criteria_box)
        create_button = QPushButton('أنشئ قرارًا')
        create_button.setObjectName('decisionSimulatorRun')
        root.addWidget(create_button)

        root.addWidget(QLabel('سيناريو جديد للقرار المحدد — الدرجات 0-10 لكل معيار:'))
        self.scenario_box = QLineEdit()
        self.scenario_box.setPlaceholderText('اسم السيناريو')
        root.addWidget(self.scenario_box)
        self.scores_box = QLineEdit()
        self.scores_box.setPlaceholderText('مثال: التكلفة:7, الوقت:5, الجودة:9')
        root.addWidget(self.scores_box)
        self.notes_box = QLineEdit()
        self.notes_box.setPlaceholderText('ملاحظات (اختياري)')
        root.addWidget(self.notes_box)
        add_button = QPushButton('أضف السيناريو')
        root.addWidget(add_button)

        evaluate_button = QPushButton('قيّم القرار المحدد واعرض التقرير')
        root.addWidget(evaluate_button)
        self.report_view = QTextBrowser()
        root.addWidget(self.report_view, 1)
        self.status_label = QLabel()
        self.status_label.setObjectName('decisionSimulatorStatus')
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        refresh_button.clicked.connect(self.refresh_decisions)
        create_button.clicked.connect(self.create_decision)
        add_button.clicked.connect(self.add_scenario)
        evaluate_button.clicked.connect(self.evaluate_selected)

        self.refresh_decisions()

    def _selected_decision_id(self) -> str:
        current = self.decisions_list.currentItem()
        return '' if current is None else str(current.data(Qt.UserRole) or '')

    def _reselect(self, decision_id: str) -> None:
        if not decision_id:
            return
        for i in range(self.decisions_list.count()):
            item = self.decisions_list.item(i)
            if str(item.data(Qt.UserRole) or '') == decision_id:
                self.decisions_list.setCurrentRow(i)
                break

    def refresh_decisions(self) -> None:
        """قائمة القرارات من نفس مخزن المحاكي الموصول بالمحادثة."""
        self.decisions_list.clear()
        try:
            rows = list(self._lab.list_decisions())
        except Exception as error:
            self.status_label.setText('تعذر جلب القرارات: ' + type(error).__name__)
            return
        if not rows:
            self.decisions_list.addItem(QListWidgetItem('لا قرارات بعد — أنشئ قرارًا بالمعايير أدناه.'))
            return
        for row in rows:
            item = QListWidgetItem(str(row.get('title', '')) + ' — سيناريوهات: ' + str(row.get('scenarios', 0)))
            item.setData(Qt.UserRole, str(row.get('id', '')))
            self.decisions_list.addItem(item)
        self.status_label.setText('القرارات: ' + str(len(rows)) + '.')

    def create_decision(self) -> None:
        try:
            title = self.title_box.text().strip()
            criteria = parse_pairs_text(self.criteria_box.text())
            created = dict(self._lab.create_decision(title, criteria))
        except Exception as error:
            self.status_label.setText('تعذر إنشاء القرار: ' + str(error)[:160])
            return
        self.title_box.clear()
        self.criteria_box.clear()
        self.status_label.setText('أُنشئ القرار: ' + str(created.get('title', '')))
        self.refresh_decisions()
        self._reselect(str(created.get('id', '')))

    def add_scenario(self) -> None:
        decision_id = self._selected_decision_id()
        if not decision_id:
            self.status_label.setText('اختر قرارًا من القائمة أولًا.')
            return
        try:
            name = self.scenario_box.text().strip()
            scores = parse_pairs_text(self.scores_box.text(), scores=True)
            notes = self.notes_box.text().strip()
            self._lab.add_scenario(decision_id, name, scores=scores, notes=notes)
        except Exception as error:
            self.status_label.setText('تعذر إضافة السيناريو: ' + str(error)[:160])
            return
        self.scenario_box.clear()
        self.scores_box.clear()
        self.notes_box.clear()
        self.status_label.setText('أُضيف السيناريو. قيّم القرار لعرض الترتيب.')
        self.refresh_decisions()
        self._reselect(decision_id)

    def evaluate_selected(self) -> None:
        decision_id = self._selected_decision_id()
        if not decision_id:
            self.status_label.setText('اختر قرارًا من القائمة أولًا.')
            return
        try:
            result = dict(self._lab.evaluate(decision_id))
        except Exception as error:
            self.status_label.setText('تعذر التقييم: ' + str(error)[:160])
            return
        self.report_view.setPlainText(format_ranking(result))
        self.status_label.setText('التقييم عرض الترتيب؛ القرار النهائي قرارك.')


def build_decision_simulator_panel(parent: Any, lab: Any) -> DecisionSimulatorPanel:
    """نقطة بناء اللوحة للاختبارات والفحص الذاتي."""
    return DecisionSimulatorPanel(lab, parent=parent)


def open_decision_simulator_dialog(parent: Any, lab: Any) -> int:
    """نقطة الربط المستخدمة من main.py عبر _open_decision_simulator_dialog."""
    dialog = QDialog(parent)
    dialog.setWindowTitle('محاكي القرار — سيناريوهات بمعاييرك الموزونة')
    dialog.resize(720, 640)
    dialog.setLayoutDirection(Qt.RightToLeft)
    lay = QVBoxLayout(dialog)
    lay.addWidget(build_decision_simulator_panel(dialog, lab))
    close = QPushButton('إغلاق')
    close.clicked.connect(dialog.accept)
    lay.addWidget(close)
    return dialog.exec()


def _run() -> int:
    """فحص ذاتي offscreen على ScenarioLab حقيقية بمجلد مؤقت."""
    import os
    import sys
    import tempfile
    from pathlib import Path

    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    _core = Path(__file__).resolve().parents[1] / "core"
    if str(_core) not in sys.path:
        sys.path.insert(0, str(_core))
    from PySide6.QtWidgets import QApplication

    from features.loky_decision_simulator import ScenarioLab

    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        lab = ScenarioLab(tmp)
        app = QApplication.instance() or QApplication([])
        panel = build_decision_simulator_panel(None, lab)
        ok = ok and 'لا قرارات' in panel.decisions_list.item(0).text()
        panel.title_box.setText('اختيار جهاز')
        panel.criteria_box.setText('التكلفة:0.5, الجودة:0.5')
        panel.create_decision()
        ok = ok and panel.decisions_list.count() == 1
        ok = ok and bool(panel._selected_decision_id())
        panel.scenario_box.setText('الخيار الأول')
        panel.scores_box.setText('التكلفة:8, الجودة:6')
        panel.add_scenario()
        ok = ok and 'أُضيف السيناريو' in panel.status_label.text()
        panel.evaluate_selected()
        text = panel.report_view.toPlainText()
        ok = ok and 'الخيار الأول' in text and 'المنهج' in text and 'الأفضل حاليًا' in text
        panel.criteria_box.setText('بدون نقطتين')
        panel.create_decision()
        ok = ok and 'تعذر إنشاء القرار' in panel.status_label.text()
        app.processEvents()
        lab.close() if hasattr(lab, "close") else None
    print('DECISION_SIMULATOR_PANEL_OK' if ok else 'DECISION_SIMULATOR_PANEL_FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(_run())
