# -*- coding: utf-8 -*-
"""قائمة أدوات الدراسة ومؤقت التركيز — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 24).

عقد ربط صارم بنمط services/commands وservices/agent_tools: `bind(**services)`
يقبل 8 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from modules.ui.i18n import active_language, translate_text

import re

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QInputDialog, QLabel,
                               QMenu, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

REQUIRED = (
    'STUDY_SUITE',
    'message_input',
    'send_message',
    'start_focus_session',
    'stop_focus_session',
    'study_tools_button',
    'study_tools_page_button',
    'window',
)
_bound: dict = {}

STUDY_SUITE = None
message_input = None
send_message = None
start_focus_session = None
stop_focus_session = None
study_tools_button = None
study_tools_page_button = None
window = None

def _tr(value):
    return translate_text(value, active_language())


def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'study_menu bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def show_study_tools_menu():
    anchor = STUDY_MENU_ANCHOR if isinstance(STUDY_MENU_ANCHOR, QWidget) else study_tools_button
    menu = QMenu(anchor)

    def add_group(title, items):
        submenu = menu.addMenu(title)
        for label, prompt in items:
            action = submenu.addAction(label)
            if prompt == '__study_center__':
                def open_study_center_from_menu(checked=False):
                    from modules.ui.study_center import show_study_center
                    show_study_center()
                action.triggered.connect(open_study_center_from_menu)
            elif prompt == '__focus_timer__':
                action.triggered.connect(lambda checked=False: show_study_focus_timer(25))
            elif prompt == '__compare__':
                def ask_compare(checked=False):
                    first, ok = QInputDialog.getText(window, 'مقارنة مفاهيم', 'اكتب المفهوم الأول:')
                    if not ok or not first.strip(): return
                    second, ok = QInputDialog.getText(window, 'مقارنة مفاهيم', 'اكتب المفهوم الثاني:')
                    if ok and second.strip():
                        message_input.setPlainText(f'قارن بين مفهومين: {first.strip()} | {second.strip()}')
                        send_message()
                action.triggered.connect(ask_compare)
            elif prompt == '__source_question__':
                def ask_source_question(checked=False):
                    question, ok = QInputDialog.getText(window, 'اسأل من الملف', 'اكتب سؤالك عن الملف المرفق أو المصدر المحفوظ:')
                    if ok and question.strip():
                        message_input.setPlainText('اسأل من الملف: ' + question.strip())
                        send_message()
                action.triggered.connect(ask_source_question)
            elif prompt == '__notebook_create__':
                def create_notebook_from_menu(checked=False):
                    title, ok = QInputDialog.getText(window, 'دفتر دراسة جديد', 'اسم الدفتر أو المادة:')
                    if ok and title.strip():
                        message_input.setPlainText('دفتر دراسة: ' + title.strip())
                        send_message()
                action.triggered.connect(create_notebook_from_menu)
            elif prompt == '__notebook_add__':
                def add_to_notebook_from_menu(checked=False):
                    notebooks = STUDY_SUITE.list_notebooks()
                    if not notebooks:
                        QMessageBox.information(window, 'دفاتر الدراسة', 'أنشئ دفترًا أولًا، ثم أرفق الملف واختر إضافته إليه.')
                        return
                    labels = [f"{row.get('title', 'دفتر')} — {row.get('subject', 'عام')} ({row.get('id', '')})" for row in notebooks]
                    choice, ok = QInputDialog.getItem(window, 'اختيار دفتر', 'أضف الملف المرفق إلى:', labels, 0, False)
                    if ok and choice:
                        notebook_id = choice.rsplit('(', 1)[-1].rstrip(')')
                        message_input.setPlainText('أضف المصدر إلى الدفتر ' + notebook_id)
                        send_message()
                action.triggered.connect(add_to_notebook_from_menu)
            elif prompt == '__tutor_start__':
                def ask_tutor_problem(checked=False):
                    problem, ok = QInputDialog.getText(window, 'المعلّم الذكي', 'اكتب المسألة اللي عايز تتحل خطوة بخطوة:')
                    if ok and problem.strip():
                        message_input.setPlainText('درّسني: ' + problem.strip())
                        send_message()
                action.triggered.connect(ask_tutor_problem)
            elif prompt == '__graph_link__':
                def ask_graph_link(checked=False):
                    first, ok = QInputDialog.getText(window, 'خريطة المعرفة', 'الموضوع المتطلب السابق:')
                    if not ok or not first.strip(): return
                    second, ok = QInputDialog.getText(window, 'خريطة المعرفة', 'الموضوع اللي بيعتمد عليه:')
                    if ok and second.strip():
                        message_input.setPlainText(f'اربط: {first.strip()} قبل {second.strip()}')
                        send_message()
                action.triggered.connect(ask_graph_link)
            elif prompt == '__teachback__':
                def ask_teachback(checked=False):
                    explanation, ok = QInputDialog.getMultiLineText(window, 'شرح عكسي',
                                                                    'اشرح الحل اللي حللناه بكلماتك:')
                    if ok and explanation.strip():
                        message_input.setPlainText('أشرح: ' + explanation.strip())
                        send_message()
                action.triggered.connect(ask_teachback)
            elif prompt == '__search_notes__':
                def ask_notes_search(checked=False):
                    query, ok = QInputDialog.getText(window, 'بحث الملاحظات', 'ابحث في ملاحظاتك عن:')
                    if ok and query.strip():
                        message_input.setPlainText('ابحث في ملاحظاتي عن ' + query.strip())
                        send_message()
                action.triggered.connect(ask_notes_search)
            elif prompt == '__search_tutor__':
                def ask_tutor_search(checked=False):
                    query, ok = QInputDialog.getText(window, 'بحث جلسات المعلّم', 'ابحث في جلساتك السابقة عن:')
                    if ok and query.strip():
                        message_input.setPlainText('ابحث في جلسات المعلّم عن ' + query.strip())
                        send_message()
                action.triggered.connect(ask_tutor_search)
            elif prompt == '__handwriting__':
                def ask_handwriting_save(checked=False):
                    path, ok = QInputDialog.getText(window, 'الكتابة اليدوية',
                                                    'مسار صورة الكتابة اليدوية (PNG/JPG):')
                    if ok and path.strip():
                        message_input.setPlainText('الكتابة اليدوية: ' + path.strip())
                        send_message()
                action.triggered.connect(ask_handwriting_save)
            elif prompt == '__search_handwriting__':
                def ask_handwriting_search(checked=False):
                    query, ok = QInputDialog.getText(window, 'بحث الكتابة اليدوية',
                                                     'ابحث في صفحات الكتابة اليدوية عن:')
                    if ok and query.strip():
                        message_input.setPlainText('ابحث في كتاباتي: ' + query.strip())
                        send_message()
                action.triggered.connect(ask_handwriting_search)
            elif prompt == '__pack_export__':
                def ask_pack_export(checked=False):
                    subject, ok = QInputDialog.getText(window, 'تصدير حزمة محتوى',
                                                       'اسم المادة (اتركها فاضية لتصدير كل المواد):')
                    if ok:
                        command = ('صدّر حزمة دراسية ' + subject.strip()) if subject.strip() \
                            else 'صدّر حزمة دراسية عام'
                        message_input.setPlainText(command)
                        send_message()
                action.triggered.connect(ask_pack_export)
            elif prompt == '__pack_import__':
                def ask_pack_import(checked=False):
                    QMessageBox.information(window, 'استيراد حزمة محتوى',
                                            'أرفق ملف الحزمة (.json) أولًا ثم اضغط موافق — الحزمة مصادر وبطاقات فقط بدون بيانات شخصية.')
                    message_input.setPlainText('استورد حزمة محتوى')
                    send_message()
                action.triggered.connect(ask_pack_import)
            elif prompt == '__anki_import__':
                def ask_anki_import(checked=False):
                    QMessageBox.information(window, 'استيراد بطاقات Anki',
                                            'أرفق ملف Anki النصي (.tsv أو .txt) أولًا ثم اضغط موافق — '
                                            'البطاقات تُستورد مستحقة للمراجعة والجدولة تبقى FSRS.')
                    message_input.setPlainText('استورد بطاقات Anki')
                    send_message()
                action.triggered.connect(ask_anki_import)
            elif prompt == '__sync_import__':
                def ask_sync_import(checked=False):
                    QMessageBox.information(window, 'استيراد ملف مزامنة',
                                            'أرفق ملف المزامنة (.json) القادم من جهازك الآخر أولًا ثم اضغط موافق — '
                                            'بيتم عمل نسخة احتياطية قبل الدمج والقواعد معلنة في النتيجة.')
                    message_input.setPlainText('استورد ملف مزامنة')
                    send_message()
                action.triggered.connect(ask_sync_import)
            elif prompt == '__routine_add__':
                def ask_routine_add(checked=False):
                    title, ok = QInputDialog.getText(window, 'روتين دراسة', 'عنوان الروتين (مثال: مراجعة رياضيات):')
                    if not ok or not title.strip(): return
                    days_text, ok = QInputDialog.getText(window, 'أيام الروتين',
                                                         'اكتب الأيام مفصولة بفاصلة (السبت، الأحد...) أو «كل يوم»:')
                    if not ok or not days_text.strip(): return
                    minutes, ok = QInputDialog.getInt(window, 'مدة الروتين', 'المدة بالدقائق:', 30, 5, 240, 5)
                    if ok:
                        message_input.setPlainText(f'أضف روتين {title.strip()} كل {days_text.strip()} {minutes} دقيقة')
                        send_message()
                action.triggered.connect(ask_routine_add)
            elif prompt == '__sync_scope__':
                def ask_sync_scope(checked=False):
                    device, ok = QInputDialog.getText(window, 'صلاحية مزامنة الدراسة',
                                                      'اسم الجهاز المربوط الذي ستمنحه صلاحية study:sync:')
                    if ok and device.strip():
                        message_input.setPlainText(f'اسمح لجهاز {device.strip()} بالمزامنة')
                        send_message()
                action.triggered.connect(ask_sync_scope)
            elif prompt == '__plan__':
                def make_plan_from_menu(checked=False):
                    subject, ok = QInputDialog.getText(window, 'خطة مذاكرة', 'اسم المادة:')
                    if not ok or not subject.strip(): return
                    topics, ok = QInputDialog.getText(window, 'موضوعات الخطة', 'اكتب الموضوعات وافصل بينها بفاصلة:')
                    if not ok or not topics.strip(): return
                    exam_date, ok = QInputDialog.getText(window, 'موعد الامتحان', 'التاريخ بصيغة YYYY-MM-DD:')
                    if not ok or not re.fullmatch(r'20\d{2}-\d{2}-\d{2}', exam_date.strip()):
                        QMessageBox.warning(window, 'تاريخ غير صحيح', 'اكتب التاريخ بصيغة YYYY-MM-DD.')
                        return
                    minutes, ok = QInputDialog.getInt(window, 'وقت المذاكرة', 'دقائق المذاكرة يوميًا:', 60, 15, 600, 15)
                    if ok:
                        message_input.setPlainText(f'خطة مذاكرة: {subject.strip()} | {topics.strip()} | {exam_date.strip()} | {minutes}')
                        send_message()
                action.triggered.connect(make_plan_from_menu)
            else:
                action.triggered.connect(lambda checked=False, value=prompt: (message_input.setPlainText(value), send_message()))

    add_group('🏠 مركز الدراسة', [
        ('افتح مركز الدراسة', '__study_center__')])
    add_group('📖 فهم المادة والمصادر', [
        ('تلخيص الملف', 'لخص الملف'), ('ملاحظات Cornell', 'ملاحظات كورنيل'),
        ('اسأل سؤالًا من الملف', '__source_question__'), ('دليل مذاكرة شامل', 'اعمل دليل مذاكرة'),
        ('قاموس المصطلحات', 'اعمل قاموس مصطلحات'), ('ورقة القوانين', 'اعمل ورقة قوانين'),
        ('قارن بين مفهومين', '__compare__'), ('خريطة ذهنية', 'اعمل خريطة ذهنية'),
        ('سجل بحثي', 'سجل بحثي'), ('ابحث في ملاحظاتي', '__search_notes__'),
        ('ابحث في جلسات المعلّم', '__search_tutor__'),
        ('عرض شرائح للمذاكرة', 'اعمل عرض شرائح'), ('عرض تفاعلي بأسئلة', 'ابدأ عرض تفاعلي'), ('حالة العرض التفاعلي', 'حالة العرض'), ('ملخص صوتي', 'اعمل ملخص صوتي'),
        ('الكتابة اليدوية (صورة → نص)', '__handwriting__'), ('صفحات الكتابة اليدوية', 'صفحات الكتابة اليدوية'),
        ('ابحث في الكتابة اليدوية', '__search_handwriting__'),
        ('مراجعة شفوية', 'مراجعة شفوية'), ('حالة المراجعة الشفوية', 'حالة المراجعة الشفوية'),
        ('وضع المعلم', 'وضع المعلم'), ('حزمة درس كاملة', 'حزمة درس'), ('حزم الدروس', 'حزم الدروس'),
        ('نسخة موحدة (SQLite)', 'اعمل نسخة موحدة'),
        ('تلخيص فيديو/محاضرة', 'لخص الفيديو')])
    add_group('📝 الاختبارات والتدريب', [
        ('اختبار تشخيصي', 'اعمل اختبار تشخيصي'), ('اختبار تكيفي 10 أسئلة', 'اختبار تكيفي 10 أسئلة'),
        ('امتحان متنوع 15 سؤال', 'اعمل امتحان متنوع 15 سؤال'),
        ('امتحان سريع 5 أسئلة', 'اعمل امتحان سريع 5 سؤال'), ('امتحان تجريبي مؤقت', 'امتحان تجريبي 10 أسئلة في 20 دقيقة'),
        ('إنشاء 20 بطاقة مراجعة', 'اعمل بطاقات مراجعة 20'),
        ('مراجعة البطاقات المستحقة', 'راجع بطاقاتي'), ('درس علاجي حسب أخطائي', 'اعمل درس علاجي'),
        ('تدريب على أخطائي', 'دربني على أخطائي'),
        ('شرح عكسي للحل (بعد جلسة المعلّم)', '__teachback__'),
        ('تعلم موجّه سؤالًا بسؤال', 'ابدأ التعلم الموجه'), ('تقييم المستوى', 'تقييم المستوى'),
        ('تحدي اليوم', 'تحدي اليوم'), ('إجابات التحدي', 'إجابات التحدي')])
    add_group('🎓 المعلّم الذكي', [
        ('ابدأ جلسة حل خطوة بخطوة', '__tutor_start__'),
        ('تلميح المعلّم', 'تلميح المعلّم'), ('كشف الخطوة', 'كشف الخطوة')])
    add_group('📅 التخطيط والمتابعة', [
        ('إنشاء دفتر دراسة', '__notebook_create__'), ('إضافة الملف إلى دفتر', '__notebook_add__'),
        ('عرض دفاتر الدراسة', 'اعرض دفاتر الدراسة'), ('خطة مذاكرة جديدة', '__plan__'),
        ('مهام خطة اليوم', 'خطة اليوم'), ('خطة الأسبوع', 'خطة الأسبوع'), ('تحديث الخطة حسب تقدمي', 'حدّث خطتي'),
        ('توصيات دراستي', 'توصيات دراستي'),
        ('ترتيب نقاط الضعف حسب المتطلبات', 'نقاط ضعفي'), ('ربط متطلب سابق', '__graph_link__'),
        ('خريطة المعرفة', 'خريطة المعرفة'), ('تصدير خريطة المعرفة تفاعليًا', 'صدّر خريطة المعرفة'),
        ('تصدير البطاقات Anki', 'صدّر بطاقاتي Anki'), ('تصدير حزمة المادة', '__pack_export__'),
        ('استيراد حزمة محتوى', '__pack_import__'), ('استيراد بطاقات Anki', '__anki_import__'),
        ('تصدير ملف مزامنة', 'صدّر ملف مزامنة'), ('استيراد ملف مزامنة', '__sync_import__'),
        ('أجهزة الرابط وصلاحيات المزامنة', 'أجهزة الرابط'), ('منح جهاز صلاحية المزامنة', '__sync_scope__'),
        ('روتين دراستي', 'روتين دراستي'), ('أضف روتين دراسة', '__routine_add__'),
        ('تقرير التقدم الدراسي', 'تقدمي الدراسي'), ('حصاد اليوم الدراسي', 'حصاد اليوم'),
        ('مؤقت تركيز 25 دقيقة', '__focus_timer__'),
        ('إيقاف التوصيات الاستباقية', 'أوقف توصيات الدراسة'),
        ('تشغيل التوصيات الاستباقية', 'شغّل توصيات الدراسة'),
        ('مراجعة اقتراحات الذكاء الاصطناعي', 'مراجعة اقتراحات الذكاء الاصطناعي'),
        ('ورقة امتحان من آخر اختبار (وضع المعلم)', 'ورقة امتحان آخر اختبار'),
        ('مختبر البرمجة', 'مختبر البرمجة'),
        ('قياس محرك الإتقان', 'قِس محرك الإتقان'), ('قياس جودة البحث', 'قِس جودة البحث'),
        ('تفعيل مختبر البرمجة', 'تفعيل مختبر البرمجة'),
        ('إيقاف مختبر البرمجة', 'أوقف مختبر البرمجة'),
        ('التمرين الأول', 'تمرين 1')])
    menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))


def show_study_focus_timer(minutes=25):
    """A small Pomodoro timer; records elapsed focus time locally."""
    dialog = QDialog(window)
    dialog.setWindowTitle(_tr('مؤقت التركيز — VEIO'))
    dialog.setMinimumWidth(330)
    layout = QVBoxLayout(dialog)
    title = QLabel('وقت تركيز بدون مقاطعة')
    title.setAlignment(Qt.AlignCenter)
    title.setObjectName('focusTitle')
    clock = QLabel(f'{int(minutes):02d}:00')
    clock.setAlignment(Qt.AlignCenter)
    clock.setObjectName('focusClock')
    status = QLabel('اضغط بدء لبدء جلسة التركيز.')
    status.setAlignment(Qt.AlignCenter)
    buttons = QHBoxLayout()
    start_btn = QPushButton('بدء')
    reset_btn = QPushButton('إعادة')
    close_btn = QPushButton('إغلاق')
    buttons.addWidget(start_btn); buttons.addWidget(reset_btn); buttons.addWidget(close_btn)
    layout.addWidget(title); layout.addWidget(clock); layout.addWidget(status); layout.addLayout(buttons)
    remaining = max(1, min(int(minutes), 180)) * 60
    elapsed = 0
    timer = QTimer(dialog); timer.setInterval(1000)
    paused = True

    def render():
        clock.setText(f'{remaining // 60:02d}:{remaining % 60:02d}')

    recorded = False

    def tick():
        nonlocal remaining, elapsed, recorded
        remaining = max(0, remaining - 1); elapsed += 1; render()
        if remaining == 0:
            timer.stop(); stop_focus_session(); start_btn.setEnabled(False); status.setText(_tr('انتهت جلسة التركيز! خذ استراحة قصيرة.'))
            try:
                STUDY_SUITE.record_study_session('جلسة تركيز', max(1, elapsed // 60), 'اكتملت جلسة المؤقت'); recorded = True
            except Exception: pass
            QMessageBox.information(dialog, _tr('انتهى وقت التركيز'), _tr('أحسنت! تم تسجيل جلسة المذاكرة.'))

    def toggle():
        nonlocal paused
        if paused:
            try:
                start_focus_session(max(1, (remaining + 59) // 60))
            except ValueError as error:
                QMessageBox.warning(dialog, 'تعذر بدء التركيز', str(error))
                return
            paused = False; timer.start(); start_btn.setText(_tr('إيقاف مؤقت')); status.setText(_tr('ركز في المهمة الحالية. إشعارات VEIO مكتومة.'))
        else:
            paused = True; timer.stop(); stop_focus_session()
            start_btn.setText(_tr('متابعة')); status.setText(_tr('المؤقت متوقف مؤقتًا؛ أُعيدت إشعارات VEIO.'))

    def flush_partial():
        # Closing or resetting early still counts the whole minutes already focused.
        nonlocal recorded
        if not recorded and elapsed >= 60:
            try:
                STUDY_SUITE.record_study_session('جلسة تركيز', elapsed // 60, 'جلسة مؤقت أُنهيت قبل اكتمالها'); recorded = True
            except Exception: pass

    def reset():
        nonlocal remaining, elapsed, paused, recorded
        timer.stop(); stop_focus_session(); flush_partial(); recorded = False; remaining = max(1, min(int(minutes), 180)) * 60; elapsed = 0; paused = True
        start_btn.setEnabled(True); start_btn.setText(_tr('بدء')); status.setText(_tr('تمت إعادة ضبط المؤقت.')); render()

    start_btn.clicked.connect(toggle); reset_btn.clicked.connect(reset); close_btn.clicked.connect(dialog.accept)
    timer.timeout.connect(tick)
    dialog.finished.connect(lambda _result: stop_focus_session())
    render(); dialog.exec()
    timer.stop(); stop_focus_session(); flush_partial()


def open_study_tools_from_page():
    global STUDY_MENU_ANCHOR
    STUDY_MENU_ANCHOR = study_tools_page_button
    try:
        show_study_tools_menu()
    finally:
        STUDY_MENU_ANCHOR = None
