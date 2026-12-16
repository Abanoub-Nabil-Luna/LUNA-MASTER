"""Settings views for local Windows control and VEIO focus mode."""
from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)


def build_windows_settings_tab(
    parent: QWidget,
    screen_consent_toggle: QCheckBox,
    screen_consent_note: QLabel,
    status_provider: Callable[[], tuple[bool, str]],
    windows_provider: Callable[[], str],
    open_features: Callable[[], Any],
) -> QWidget:
    """Build a page that exposes only consent-gated, read-only window discovery."""
    page = QWidget(parent)
    page.setObjectName("windowsAutomationSettingsPage")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(10)

    intro = QLabel(
        "UI Automation محلي للتحكم في النوافذ وعناصرها. "
        "لا يتم تشغيل أوامر نظام حرة من هذه الصفحة."
    )
    intro.setWordWrap(True)
    intro.setObjectName("workspaceCardHint")
    layout.addWidget(intro)
    layout.addWidget(screen_consent_toggle)
    layout.addWidget(screen_consent_note)

    status = QLabel("")
    status.setObjectName("windowsAutomationStatus")
    status.setWordWrap(True)
    status.setObjectName("workspaceCardHint")
    layout.addWidget(status)

    actions = QHBoxLayout()
    scan_button = QPushButton("فحص النوافذ المفتوحة")
    scan_button.setObjectName("windowsAutomationScan")
    features_button = QPushButton("إدارة مهارة فهم الشاشة")
    features_button.setObjectName("windowsAutomationFeatures")
    actions.addWidget(scan_button)
    actions.addWidget(features_button)
    layout.addLayout(actions)

    output = QTextBrowser()
    output.setObjectName("windowsAutomationOutput")
    output.setMinimumHeight(150)
    output.setPlaceholderText("تظهر هنا أسماء النوافذ المرئية بعد طلب الفحص.")
    layout.addWidget(output, 1)

    def refresh_status() -> bool:
        try:
            allowed, explanation = status_provider()
            allowed = bool(allowed)
            status.setText(str(explanation))
        except Exception as exc:
            allowed = False
            status.setText("تعذر التحقق من جاهزية Windows UIA: " + type(exc).__name__)
        scan_button.setEnabled(allowed)
        return allowed

    def scan_windows() -> None:
        if not refresh_status():
            output.setPlainText("الفحص غير متاح. راجع الموافقة المحلية والمهارة ووضع الخصوصية.")
            return
        try:
            output.setPlainText(str(windows_provider()))
        except Exception as exc:
            output.setPlainText("تعذر فحص النوافذ: " + type(exc).__name__)
        refresh_status()

    scan_button.clicked.connect(scan_windows)
    features_button.clicked.connect(open_features)
    screen_consent_toggle.toggled.connect(lambda _checked: refresh_status())
    status_timer = QTimer(page)
    status_timer.setInterval(1500)
    status_timer.timeout.connect(refresh_status)
    status_timer.start()
    page._windows_status_timer = status_timer
    refresh_status()
    return page


def build_focus_settings_tab(
    parent: QWidget,
    focus_module: Any,
    state: dict,
    start_session: Callable[[int, bool], str],
    stop_session: Callable[[], str],
    open_windows_focus_settings: Callable[[], str],
) -> QWidget:
    """Build a persisted VEIO focus panel; Windows Focus Assist remains user-controlled."""
    page = QWidget(parent)
    page.setObjectName("veioFocusSettingsPage")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.setSpacing(10)

    intro = QLabel(
        "وضع التركيز يكتم إشعارات VEIO أثناء جلسة محددة ويؤجل المبادرات. "
        "لا يغيّر إعدادات Windows دون اختيارك."
    )
    intro.setWordWrap(True)
    intro.setObjectName("workspaceCardHint")
    layout.addWidget(intro)

    duration_row = QHBoxLayout()
    duration_row.addWidget(QLabel("مدة الجلسة"))
    duration = QComboBox()
    for minutes in (25, 50, 90, 120):
        duration.addItem(f"{minutes} دقيقة", minutes)
    duration_row.addWidget(duration, 1)
    layout.addLayout(duration_row)

    allow_reminders = QCheckBox("السماح بالتذكيرات الصريحة أثناء التركيز")
    try:
        allow_reminders.setChecked(bool(focus_module.settings(state).get("allow_reminders", False)))
    except Exception:
        allow_reminders.setChecked(False)
    layout.addWidget(allow_reminders)

    status = QLabel("")
    status.setWordWrap(True)
    status.setObjectName("workspaceCardHint")
    layout.addWidget(status)

    actions = QHBoxLayout()
    start_button = QPushButton("ابدأ التركيز")
    stop_button = QPushButton("أوقف التركيز")
    actions.addWidget(start_button)
    actions.addWidget(stop_button)
    layout.addLayout(actions)

    windows_button = QPushButton("افتح إعدادات Focus Assist في Windows")
    layout.addWidget(windows_button)

    note = QLabel(
        "التركيز داخل VEIO يكتم إشعارات التطبيق فقط. فتح Focus Assist يوصلك لإعدادات Windows؛ "
        "اختيار Priority only أو Alarms only أو إيقافه يظل بيدك."
    )
    note.setWordWrap(True)
    note.setObjectName("workspaceCardHint")
    layout.addWidget(note)
    layout.addStretch(1)

    def refresh() -> None:
        try:
            current = focus_module.status(state)
            status.setText(focus_module.describe(state))
            if current.get("active"):
                status.setText(
                    focus_module.describe(state)
                    + f"\nالوقت المتبقي: {current.get('remaining_minutes', 0)} دقيقة."
                )
            start_button.setEnabled(not bool(current.get("active")))
            stop_button.setEnabled(bool(current.get("active")))
            allow_reminders.setEnabled(not bool(current.get("active")))
        except Exception as exc:
            status.setText("تعذر قراءة حالة التركيز: " + type(exc).__name__)
            start_button.setEnabled(False)
            stop_button.setEnabled(False)

    def start() -> None:
        try:
            result = start_session(int(duration.currentData() or 25), allow_reminders.isChecked())
            status.setText(str(result))
        except Exception as exc:
            status.setText("تعذر بدء التركيز: " + type(exc).__name__)
        refresh()

    def stop() -> None:
        try:
            status.setText(str(stop_session()))
        except Exception as exc:
            status.setText("تعذر إيقاف التركيز: " + type(exc).__name__)
        refresh()

    def open_settings() -> None:
        try:
            status.setText(str(open_windows_focus_settings()))
        except Exception as exc:
            status.setText("تعذر فتح إعدادات Windows: " + type(exc).__name__)

    start_button.clicked.connect(start)
    stop_button.clicked.connect(stop)
    windows_button.clicked.connect(open_settings)

    refresh_timer = QTimer(page)
    refresh_timer.setInterval(1000)
    refresh_timer.timeout.connect(refresh)
    refresh_timer.start()
    page._focus_refresh_timer = refresh_timer  # keep a strong Python reference
    refresh()
    return page
