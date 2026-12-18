# -*- coding: utf-8 -*-
"""جسر لوحة المهام — TaskBoard + حالات المصادر إلى خيط الواجهة بأمان.

المرحلة 1 من توصيل Proactive Core (تقرير VEIO §3-A):
- **لا منطق قرارات هنا**: اللوحة مرآة عرض فقط — القرار والتنفيذ يبقيان في
  BackgroundHost/ProactiveJudge وصندوق الموافقات المركزي.
- **حدود الخيط**: TaskBoard/SourceRegistry تعيش على ناقل الخلفية؛ هذا الجسر
  يقرأ اللقطات على مؤقت داخل خيط الواجهة (QTimer) ويبثها كإشارة Qt — لا
  استدعاء عكسي من خيط الخلفية إلى Widgets مباشرة.
- **صدق المصادر**: حالات المصادر تأتي من `setup_report()` كما هي
  (needs_setup/not_polled/ready/error) — بلا تجميل وبلا أي اتصال شبكي هنا.
- عقد ربط صارم: المُنشئ يرفض خدمة ناقصة أو زائدة (fail-closed) بنمط
  modules/ui/bridges.py.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QObject, QTimer, Signal, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from modules.ui.i18n import active_language, translate_text

REQUIRED = ('task_board', 'source_registry', 'background_host', 'LOK')

_SOURCES_STATE_LABEL = {
    'needs_setup': 'يحتاج إعدادًا',
    'not_polled': 'لم يُستقصأ بعد',
    'ready': 'جاهز',
    'error': 'خطأ',
}


def _require_services(**services) -> dict:
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'taskboard bridge bind: missing={missing} extra={extra}')
    return services


def build_snapshot(task_board, source_registry, background_host) -> dict:
    """لقطة عرض موحدة — قراءة صرفة من اللوحات المقفولة، بلا Qt وبلا شبكة."""
    board = task_board.snapshot() if task_board is not None else {}
    sources = source_registry.setup_report() if source_registry is not None else []
    host_stats: dict = {}
    if background_host is not None:
        with_count = background_host.poll_sources()
        host_stats = {'poll_sources': with_count,
                      'last_poll_stats': dict(getattr(background_host, 'last_poll_stats', {}))}
    return {'tasks': board.get('tasks', []),
            'pending_approvals': board.get('pending_approvals', []),
            'decisions': board.get('decisions', []),
            'last_brief': board.get('last_brief', {}),
            'counts': board.get('counts', {}),
            'sources': sources,
            'host': host_stats}


def _tr(value: str) -> str:
    return translate_text(value, active_language())


def format_snapshot(snapshot: dict) -> str:
    """Format localized UI labels; escape all dynamic task and permission data."""
    lines: list[str] = []
    counts = snapshot.get('counts', {})
    if counts:
        buckets = ' · '.join(
            f'{escape(_tr(str(name)))}: {escape(str(count))}'
            for name, count in sorted(counts.items())
        )
        lines.append(f'<b>{escape(_tr("المهام"))}</b> — {buckets}')
    else:
        lines.append(
            f'<b>{escape(_tr("المهام"))}</b> — {escape(_tr("لا مهام مرآة بعد"))}'
        )
    reconciliation_tasks = []
    for task in snapshot.get('tasks', []):
        state = str(task.get('state', '')).casefold()
        has_reconciliation_event = any(
            str(event.get('kind', '')).casefold() == 'needs_reconciliation'
            for event in task.get('events', [])
        )
        if state == 'needs_reconciliation' or has_reconciliation_event:
            reconciliation_tasks.append(task)
    if reconciliation_tasks:
        lines.append(f'<b>{escape(_tr("مهام تحتاج مصالحة"))}</b>')
        for task in reconciliation_tasks[:5]:
            title = str(
                task.get('goal') or task.get('task_id') or '?'
            )[:100]
            state = str(task.get('state', '')).casefold()
            suffix = (
                _tr('ملغاة — أثر خارجي غير محسوم')
                if state == 'cancelled'
                else _tr('بانتظار المصالحة')
            )
            lines.append(f'• {escape(title)} — {escape(suffix)}')
        if len(reconciliation_tasks) > 5:
            lines.append(
                f'• +{len(reconciliation_tasks) - 5} {escape(_tr("أخرى"))}'
            )

    approvals = snapshot.get('pending_approvals', [])
    if approvals:
        lines.append(f'<b>{escape(_tr("موافقات معلقة"))}</b>')
        for approval in approvals[:5]:
            action = escape(str(approval.get('action', '?')))
            permission = escape(str(approval.get('permission', '?')))
            lines.append(f"• {action} — {permission}")
        if len(approvals) > 5:
            lines.append(f'• +{len(approvals) - 5} {escape(_tr("أخرى"))}')
    else:
        lines.append(escape(_tr("موافقات معلقة: لا شيء")))
    decisions = snapshot.get('decisions', [])
    if decisions:
        lines.append(f'<b>{escape(_tr("آخر القرارات الاستباقية"))}</b>')
        for decision in decisions[:5]:
            lines.append(f"• {escape(str(decision.get('decision', '?')))}")
    sources = snapshot.get('sources', [])
    if sources:
        summary: dict[str, int] = {}
        for row in sources:
            state = str(row.get('status', ''))
            summary[state] = summary.get(state, 0) + 1
        parts = [
            f'{escape(_tr(_SOURCES_STATE_LABEL.get(state, state)))}: {count}'
            for state, count in sorted(summary.items())
        ]
        lines.append(f'<b>{escape(_tr("المصادر"))}</b> — ' + ' · '.join(parts))
        unready = [
            escape(str(row.get('id', '')))
            for row in sources if row.get('status') == 'needs_setup'
        ]
        if unready:
            lines.append(
                escape(_tr("ربط الحسابات مطلوب قبل أي استقصاء: "))
                + ', '.join(unready)
            )
    return '<br>'.join(lines) if lines else ''


class TaskBoardBridge(QObject):
    """يبث لقطة اللوحة دوريًا على خيط الواجهة — بلا منطق قرار وبلا شبكة."""

    snapshotReady = Signal(dict)

    def __init__(self, *, task_board, source_registry, background_host, LOK,
                 interval_ms: int = 2000, parent=None):
        super().__init__(parent)
        _require_services(task_board=task_board, source_registry=source_registry,
                          background_host=background_host, LOK=LOK)
        self._task_board = task_board
        self._source_registry = source_registry
        self._background_host = background_host
        self._LOK = LOK
        self._timer = QTimer(self)
        self._timer.setInterval(max(500, int(interval_ms)))
        self._timer.timeout.connect(self.refresh)

    def start(self) -> None:
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def refresh(self) -> None:
        """قراءة واحدة للقطة وبثّها — فشل القراءة مرصود ولا يُسقط المؤقت."""
        try:
            snapshot = build_snapshot(
                self._task_board, self._source_registry, self._background_host)
        except Exception as exc:
            try:
                self._LOK.audit('taskboard_bridge_error', {'error': repr(exc)[:200]})
            except Exception:
                pass
            return
        self.snapshotReady.emit(snapshot)


def build_taskboard_panel(parent=None) -> QFrame:
    """هامش جانبي بنمط هامش المصادر — مخفي افتراضيًا حتى يُظهره التوصيل."""
    panel = QFrame(parent)
    panel.setObjectName('taskboardPanel')
    panel.setFixedWidth(288)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    head = QHBoxLayout()
    head.setSpacing(6)
    eyebrow = QLabel('PROACTIVE')
    eyebrow.setObjectName('eyebrow')
    hide_button = QPushButton('×')
    hide_button.setObjectName('topIcon')
    hide_button.setToolTip('إخفاء لوحة المهام')
    hide_button.setCursor(Qt.PointingHandCursor)
    hide_button.setFixedSize(28, 26)
    head.addWidget(eyebrow)
    head.addStretch(1)
    head.addWidget(hide_button)
    layout.addLayout(head)
    body = QLabel()
    body.setObjectName('taskboardBody')
    body.setWordWrap(True)
    body.setTextInteractionFlags(Qt.TextBrowserInteraction)
    body.setAlignment(Qt.AlignTop)
    layout.addWidget(body, 1)
    note = QLabel('مرآة عرض فقط — القرار والموافقة عبر البوابة المركزية')
    note.setObjectName('sideNote')
    note.setWordWrap(True)
    layout.addWidget(note)
    hide_button.clicked.connect(panel.hide)
    panel.hide()
    return panel


def update_taskboard_panel(panel: QFrame, snapshot: dict) -> None:
    """تحديث نص اللوحة من إشارة الجسر — يعرض فقط ما في اللقطة كما هي."""
    if panel is None:
        return
    body = panel.findChild(QLabel, 'taskboardBody')
    if body is not None:
        body.setText(format_snapshot(snapshot))
