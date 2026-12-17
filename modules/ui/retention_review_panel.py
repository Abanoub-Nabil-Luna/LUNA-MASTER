"""لوحة استرجاع الأرشيف ومراجعة مرشحي الاحتفاظ — نظام #49 (digital_archive).

سطح مراجعة بشري فوق ArchiveIndex: استرجاع بالبحث والوسم عبر
list_archived، وقائمة المرشحين المعلّقين عبر pending_retention_candidates،
وتسجيل قرار (keep / archive / delete_approved / dismiss) عبر
record_retention_decision. «delete_approved» توثيق موافقة المستخدم فقط —
لا حذف هنا إطلاقًا؛ الحذف الفعلي خارج هذه الواجهة في مسار بوابة الصلاحيات
المركزية. كل فشل يظهر في شريط الحالة دون تعطيل اللوحة.
"""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

DECISIONS: tuple[tuple[str, str], ...] = (
    ('keep', 'قرار: احتفظ'),
    ('archive', 'قرار: أرشف'),
    ('delete_approved', 'قرار: موافقة حذف (توثيق فقط — لا تنفيذ هنا)'),
    ('dismiss', 'قرار: تجاهل'),
)
ALLOWED_KEYS = tuple(key for key, _label in DECISIONS)
DECISION_AR = {'keep': 'احتفظ', 'archive': 'أرشف',
               'delete_approved': 'موافقة حذف (توثيق)', 'dismiss': 'تجاهل'}


def format_candidate(item: dict[str, Any]) -> str:
    """سطر عرض واحد لمرشح/سجل أرشيف: الاسم · وقت الفهرسة · الوسوم · المسار."""
    path = str(item.get('path', ''))
    name = str(item.get('name') or (path.rsplit('/', 1)[-1] if path else '') or 'بدون اسم')
    indexed = str(item.get('indexed_at', '') or '؟')
    tags = ', '.join(str(t) for t in (item.get('tags') or [])) or 'بلا وسوم'
    return name + ' · ' + indexed + ' · ' + tags + ' · ' + path


def describe_history(rows: list[dict[str, Any]]) -> str:
    """نص سجل قرارات مرشح (ملحق-فقط) بترتيبها المحفوظ."""
    if not rows:
        return 'لا قرارات سابقة لهذا المرشح.'
    lines = []
    for row in rows:
        label = DECISION_AR.get(str(row.get('decision', '')), str(row.get('decision', '')))
        line = '[' + str(row.get('decided_at', '')) + '] ' + label
        note = str(row.get('note') or '').strip()
        if note:
            line += ' — ' + note
        lines.append(line)
    return '\n'.join(lines)


class RetentionReviewPanel(QWidget):
    """قراءة الاسترجاع + قرارات المراجعة؛ لا ينفذ أي حذف ولا يلمس الملفات الأصلية."""

    def __init__(self, service: Any, parent: Any = None) -> None:
        super().__init__(parent)
        self._service = service
        root = QVBoxLayout(self)
        self.setObjectName('retentionReviewPanel')
        title = QLabel('استرجاع الأرشيف ومراجعة مرشحي الاحتفاظ — قرارات بشرية موثقة، بلا حذف من هنا.')
        title.setWordWrap(True)
        title.setObjectName('retentionReviewTitle')
        root.addWidget(title)

        search_row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setObjectName('retentionReviewSearch')
        self.search_box.setPlaceholderText('ابحث في الأرشيف (الاسم والمحتوى المفهرس)')
        self.tag_box = QLineEdit()
        self.tag_box.setObjectName('retentionReviewSearch')
        self.tag_box.setPlaceholderText('وسم (اختياري)')
        search_button = QPushButton('استرجاع')
        search_row.addWidget(self.search_box, 2)
        search_row.addWidget(self.tag_box, 1)
        search_row.addWidget(search_button)
        root.addLayout(search_row)
        self.results_list = QListWidget()
        self.results_list.setObjectName('retentionReviewResults')
        self.results_list.setMaximumHeight(140)
        root.addWidget(self.results_list)

        cand_row = QHBoxLayout()
        self.days_box = QLineEdit()
        self.days_box.setObjectName('retentionReviewSearch')
        self.days_box.setPlaceholderText('أقدم من كم يومًا؟')
        refresh_button = QPushButton('تحديث المرشحين المعلّقين')
        cand_row.addWidget(self.days_box, 1)
        cand_row.addWidget(refresh_button)
        root.addLayout(cand_row)
        self.candidates_list = QListWidget()
        self.candidates_list.setObjectName('retentionReviewCandidates')
        root.addWidget(self.candidates_list, 1)

        note_row = QHBoxLayout()
        self.note_box = QLineEdit()
        self.note_box.setObjectName('retentionReviewSearch')
        self.note_box.setPlaceholderText('ملاحظة اختيارية على القرار')
        note_row.addWidget(self.note_box, 1)
        root.addLayout(note_row)
        decision_row = QHBoxLayout()
        for key, label in DECISIONS:
            button = QPushButton(label)
            button.setObjectName('retentionReviewDecide')
            button.clicked.connect(lambda checked=False, k=key: self.record_decision(k))
            decision_row.addWidget(button)
        root.addLayout(decision_row)

        self.history_view = QTextBrowser()
        self.history_view.setObjectName('retentionReviewHistory')
        self.history_view.setMaximumHeight(110)
        root.addWidget(self.history_view)
        self.status_label = QLabel()
        self.status_label.setObjectName('retentionReviewStatus')
        self.status_label.setWordWrap(True)
        self.status_label.setText('اختر مرشحًا وسجّل قرارًا؛ الاسترجاع للقراءة فقط.')
        root.addWidget(self.status_label)

        search_button.clicked.connect(self.run_search)
        refresh_button.clicked.connect(self.refresh_candidates)
        self.candidates_list.currentItemChanged.connect(lambda *_args: self.show_history())

        try:
            days = self._service.archive_retention_days()
        except Exception:
            days = None
        self.days_box.setText('' if days is None else str(int(days)))
        self.refresh_candidates()

    def _index(self) -> Any:
        return self._service.archive_index()

    def _selected_candidate_path(self) -> str:
        current = self.candidates_list.currentItem()
        return '' if current is None else str(current.data(Qt.UserRole) or '')

    def run_search(self) -> None:
        """استرجاع للقراءة عبر خدمة المجموعة المبوّبة."""
        self.results_list.clear()
        query = self.search_box.text().strip()
        tag = self.tag_box.text().strip() or None
        try:
            rows = list(self._service.list_archived(query=query, tag=tag))
        except Exception as error:
            self.status_label.setText('تعذر الاسترجاع: ' + type(error).__name__)
            return
        if not rows:
            self.results_list.addItem(QListWidgetItem('لا نتائج.'))
            self.status_label.setText('لا نتائج لهذا البحث.')
            return
        for row in rows[:100]:
            item = QListWidgetItem(format_candidate(row))
            item.setData(Qt.UserRole, str(row.get('path', '')))
            self.results_list.addItem(item)
        self.status_label.setText('نتائج الاسترجاع: ' + str(min(len(rows), 100)) + ' من ' + str(len(rows)) + '.')

    def refresh_candidates(self) -> None:
        """المرشحون المعلّقون فقط (بلا قرار بعد) ضمن عمر محدد."""
        self.candidates_list.clear()
        try:
            text = self.days_box.text().strip()
            days = float(text) if text else 0.0
            if days <= 0:
                self.status_label.setText('اكتب عددًا موجبًا للأيام لعرض المرشحين المعلّقين.')
                return
            rows = list(self._index().pending_retention_candidates(older_than_days=days))
        except Exception as error:
            self.status_label.setText('تعذر جلب المرشحين: ' + type(error).__name__)
            return
        if not rows:
            self.candidates_list.addItem(QListWidgetItem('لا مرشحين معلّقين ضمن هذا العمر.'))
            self.history_view.setPlainText('')
            return
        for row in rows[:200]:
            item = QListWidgetItem(format_candidate(row))
            item.setData(Qt.UserRole, str(row.get('path', '')))
            self.candidates_list.addItem(item)
        self.status_label.setText('مرشحون معلّقون: ' + str(len(rows)) + '. اختر مرشحًا وسجّل قرارًا.')

    def show_history(self) -> None:
        self.show_history_for(self._selected_candidate_path())

    def show_history_for(self, path: str) -> None:
        if not path:
            self.history_view.setPlainText('')
            return
        try:
            rows = list(self._index().retention_history(path))
        except Exception as error:
            self.history_view.setPlainText('تعذر جلب السجل: ' + type(error).__name__)
            return
        self.history_view.setPlainText(describe_history(rows))

    def record_decision(self, decision: str) -> None:
        """توثيق قرار المراجعة في السجل الملحق-فقط؛ لا حذف ولا حركة ملفات."""
        path = self._selected_candidate_path()
        if not path:
            self.status_label.setText('اختر مرشحًا من القائمة أولًا.')
            return
        if decision not in ALLOWED_KEYS:
            self.status_label.setText('قرار غير معروف: ' + str(decision))
            return
        note = self.note_box.text().strip() or None
        try:
            result = dict(self._index().record_retention_decision(path, decision, note=note))
        except Exception as error:
            self.status_label.setText('تعذر تسجيل القرار: ' + type(error).__name__)
            return
        status = str(result.get('status', ''))
        if status.startswith('error'):
            self.status_label.setText('رُفض تسجيل القرار (' + status + ').')
            return
        label = DECISION_AR.get(decision, decision)
        self.status_label.setText('وُثّق القرار (' + label + ') في السجل الملحق-فقط. لم يُحذف أي ملف.')
        self.note_box.clear()
        self.refresh_candidates()
        self.show_history_for(path)


def build_retention_review_panel(parent: Any, service: Any) -> RetentionReviewPanel:
    """نقطة الربط المستخدمة من main.py في صفحة الأرشيف الذكي (47)."""
    return RetentionReviewPanel(service, parent=parent)


def _run() -> int:
    """فحص ذاتي offscreen بهخدمة وهمية: مرشح، قرار، سجل، وبحث."""
    import os

    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication

    class _FakeIndex:
        def __init__(self) -> None:
            self.decisions: list[dict[str, Any]] = []

        def pending_retention_candidates(self, *, older_than_days: float, tags=None) -> list[dict[str, Any]]:
            if self.decisions:
                return []
            return [{'path': 'C:/docs/a.txt', 'name': 'a.txt',
                    'indexed_at': '2026-01-01T00:00:00+00:00', 'tags': ['مرفقات']}]

        def record_retention_decision(self, path, decision, *, note=None) -> dict[str, Any]:
            self.decisions.append({'path': path, 'decision': decision, 'note': note})
            return {'status': 'recorded', 'decision': decision}

        def retention_history(self, path) -> list[dict[str, Any]]:
            return [{'decision': d['decision'], 'note': d['note'],
                     'decided_at': '2026-01-02T00:00:00+00:00'} for d in self.decisions if d['path'] == path]

    class _FakeService:
        def __init__(self, index: _FakeIndex) -> None:
            self._index = index

        def archive_index(self) -> _FakeIndex:
            return self._index

        def archive_retention_days(self) -> int:
            return 30

        def list_archived(self, query: str = "", tag=None) -> list[dict[str, Any]]:
            return [{'path': 'C:/docs/a.txt', 'name': 'a.txt',
                    'indexed_at': '2026-01-01T00:00:00+00:00', 'tags': ['مرفقات']}]

    app = QApplication.instance() or QApplication([])
    fake_index = _FakeIndex()
    panel = build_retention_review_panel(None, _FakeService(fake_index))
    ok = panel.candidates_list.count() == 1 and 'معلّقون' in panel.status_label.text()
    panel.candidates_list.setCurrentRow(0)
    ok = ok and 'لا قرارات سابقة' in panel.history_view.toPlainText()
    panel.record_decision('keep')
    ok = ok and len(fake_index.decisions) == 1 and fake_index.decisions[0]['decision'] == 'keep'
    ok = ok and 'وُثّق القرار' in panel.status_label.text()
    ok = ok and 'احتفظ' in panel.history_view.toPlainText()
    panel.run_search()
    ok = ok and panel.results_list.count() == 1
    app.processEvents()
    print('RETENTION_REVIEW_PANEL_OK' if ok else 'RETENTION_REVIEW_PANEL_FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(_run())
