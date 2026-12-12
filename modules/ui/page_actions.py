# -*- coding: utf-8 -*-
"""أفعال الصفحات (ملفات/ذاكرة/دراسة/دردشة/قدرات) — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 25).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
31 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from PySide6.QtCore import (Qt, QTimer, QThread, Signal, Slot, QUrl, QPointF, QRectF, QObject,
                            QPropertyAnimation, QEasingCurve, QAbstractAnimation, QEvent)
from PySide6.QtGui import (QTextCursor, QFont, QAction, QColor, QBrush, QDesktopServices, QIcon,
                           QPainter, QPainterPath, QRadialGradient, QPen, QShortcut, QKeySequence,
                           QFontDatabase, QCursor)
from PySide6.QtWidgets import (
    QApplication, QWidget, QDialog, QLabel, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLineEdit, QPushButton, QFrame, QComboBox, QScrollArea, QSlider,
    QStackedWidget, QSizePolicy, QStyle, QFileDialog, QListWidget,
    QListWidgetItem, QTextBrowser, QCheckBox, QSplitter, QMessageBox, QMenu, QTabWidget, QInputDialog,
    QGridLayout, QToolButton, QGraphicsDropShadowEffect
)
from pathlib import Path
from urllib.parse import quote, unquote
import lok_ui_kit as UI
import sys, os, html, json, re, uuid, psutil, subprocess, asyncio, tempfile, threading, time

REQUIRED = (
    'BASE_DIR',
    'CAPABILITIES',
    'LOK',
    'PARTIAL_FEATURES',
    'active_session',
    'add_chat_message',
    'ask_field',
    'attach_paths',
    'chat_hint',
    'chat_page',
    'chat_search',
    'files_feedback',
    'memory_page_feedback',
    'message_input',
    'pages',
    'refresh_files_page',
    'refresh_memory_page',
    'regenerate_last_reply',
    'save_memory',
    'search_field',
    'send_message',
    'show_state_banner',
    'speak_text',
    'stop_audio',
    'study_feedback',
    'study_query',
    'sync_dashboard_context_badge',
    'tts_workers',
    'typing_label',
    'typing_state',
    'window',
)
_bound: dict = {}

BASE_DIR = None
CAPABILITIES = None
LOK = None
PARTIAL_FEATURES = None
active_session = None
add_chat_message = None
ask_field = None
attach_paths = None
chat_hint = None
chat_page = None
chat_search = None
files_feedback = None
memory_page_feedback = None
message_input = None
pages = None
refresh_files_page = None
refresh_memory_page = None
regenerate_last_reply = None
save_memory = None
search_field = None
send_message = None
show_state_banner = None
speak_text = None
stop_audio = None
study_feedback = None
study_query = None
sync_dashboard_context_badge = None
tts_workers = None
typing_label = None
typing_state = None
window = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'page_actions bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def add_files_from_page():
    paths, _ = QFileDialog.getOpenFileNames(window, 'اختيار ملفات', '', 'كل الملفات (*);;مستندات (*.pdf *.docx *.xlsx *.xlsm *.pptx);;صور (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.gif);;ملفات نصية وبرمجية (*.txt *.md *.py *.js *.json *.html *.css *.csv *.log *.sql)')
    if paths:
        added = attach_paths(paths)
        files_feedback.setText('تمت إضافة: ' + ('، '.join(added) if added else 'لا توجد ملفات جديدة'))
        refresh_files_page()


def add_memory_from_page():
    fact, accepted = QInputDialog.getMultiLineText(window, 'إضافة إلى ذاكرة LUNA', 'المعلومة التي تريد حفظها:')
    if not accepted or not fact.strip(): return
    memory_page_feedback.setText(save_memory(fact.strip()))
    refresh_memory_page()


def attach_study_source():
    paths, _ = QFileDialog.getOpenFileNames(window, 'اختيار مصدر دراسي', '', 'ملفات الدراسة (*);;PDF (*.pdf);;Word (*.docx);;صور (*.png *.jpg *.jpeg *.webp)')
    if not paths: return
    added = attach_paths(paths)
    study_feedback.setText('تم إرفاق: ' + ('، '.join(added) if added else 'لا توجد ملفات جديدة'))
    if added:
        message_input.setPlainText('لخص المصادر المرفقة، واستخرج أهم النقاط والتعريفات والأسئلة المحتملة.')
        pages.setCurrentWidget(chat_page)


def submit_study_query():
    prompt = study_query.toPlainText().strip()
    if not prompt:
        study_feedback.setText('اكتب السؤال أو المهمة الدراسية أولًا.'); return
    message_input.setPlainText(prompt)
    pages.setCurrentWidget(chat_page)
    send_message()


def _send_from_home():
    text = ask_field.text().strip()
    if not text:
        return
    pages.setCurrentWidget(chat_page)
    message_input.setPlainText(text)
    send_message()


def _top_search_submitted():
    pages.setCurrentWidget(chat_page)
    chat_search.setText(search_field.text()); chat_search.setFocus()


def handle_chat_link(url):
    scheme, host = url.scheme(), url.host()
    if url.isLocalFile():
        try:
            local = Path(url.toLocalFile()).resolve()
            local.relative_to(BASE_DIR.resolve())  # روابط الملفات التي ينشئها LOKY فقط
            if local.is_file():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(local)))
                flash_hint('تم فتح الملف')
            else:
                flash_hint('الملف غير موجود')
        except Exception:
            flash_hint('رابط الملف غير صالح أو خارج مجلد المشروع')
    elif scheme == 'copy' and host == 'code':
        try:  # المسار المشفّر كما كُتب، ثم فك الترميز مرة واحدة فقط
            encoded = url.path(QUrl.FullyEncoded)
        except Exception:
            encoded = url.path()
        QApplication.clipboard().setText(unquote(encoded.lstrip('/')))
        flash_hint('تم نسخ الكود')
    elif scheme == 'act':
        try:
            index = int(url.path().lstrip('/'))
        except ValueError:
            return
        item = message_at(index)
        if item is None:
            return
        if host == 'copy':
            QApplication.clipboard().setText(str(item.get('message', '')))
            flash_hint('تم نسخ الرد')
        elif host == 'speak':
            speak_text(str(item.get('message', '')), force=True)
        elif host == 'regen':
            if index == len(active_session().get('messages', [])) - 1:
                regenerate_last_reply()
            else:
                flash_hint('إعادة التوليد متاحة لآخر رد من LUNA فقط')


def message_at(index):
    messages = active_session().get('messages', [])
    return messages[index] if 0 <= index < len(messages) else None


def flash_hint(text):
    chat_hint.setText(text)
    show_state_banner('success' if str(text).startswith('\u062a\u0645') else 'empty', str(text), timeout_ms=2600)
    QTimer.singleShot(2200, lambda: chat_hint.setText(UI.DEFAULT_HINT))


def tick_typing():
    typing_state['step'] += 1
    typing_label.setText(UI.typing_text(typing_state['step']))


def run_action(box, callback, dialog):
    try: box.setPlainText(json.dumps(callback(),ensure_ascii=False,indent=2,default=str))
    except Exception as error: QMessageBox.warning(dialog,'تعذر تنفيذ الميزة',str(error))


def set_capability(key, enabled):
    try:
        CAPABILITIES.set_enabled(key, enabled)
        # Keep the safety coordinator's live config synchronized for existing gates.
        LOK.config.setdefault('features', {})[key] = bool(enabled)
        if key == 'computer_control':
            LOK.config.setdefault('features', {})['computer_control'] = bool(enabled)
        LOK.audit('feature_toggle', {'feature': key, 'enabled': bool(enabled)})
    except Exception as error:
        QMessageBox.warning(window, 'تعذر حفظ الإعداد', str(error))


def toggle_dashboard_context(enabled):
    set_capability('proactive_context', enabled)
    QTimer.singleShot(160, sync_dashboard_context_badge)


def update_download_monitor():
    if LOK.emergency_stopped or not CAPABILITIES.enabled('download_monitor'):
        return
    try:
        report = PARTIAL_FEATURES.monitor_downloads()
        should_notify = report.startswith(('رصدت ', 'تنزيلات لم يكتمل نقلها بعد:'))
        if should_notify and report != PARTIAL_FEATURES.state.get('download_monitor_last_notice'):
            add_chat_message('مراقبة التنزيلات', report)
            PARTIAL_FEATURES.state['download_monitor_last_notice'] = report
            PARTIAL_FEATURES._save()
        elif not should_notify:
            PARTIAL_FEATURES.state.pop('download_monitor_last_notice', None)
    except Exception as error:
        LOK.audit('download_monitor_error', {'error': str(error)[:300]})


def cleanup_audio_files():
    stop_audio()
    for tts in list(tts_workers):
        try:
            tts.cancel()
            if tts.isRunning(): tts.wait(5000)
        except Exception:
            pass


def _toggle_window_maximized():
    if window.isMaximized():
        window.showNormal()
    else:
        window.showMaximized()


def _provider_icon(provider):
    # Chat selector intentionally uses emoji only; no model names or provider logos.
    return QIcon()


def learning_finished(message):
    add_chat_message('التعلم المستقل', str(message), '#7ee787')
