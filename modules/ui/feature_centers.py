# -*- coding: utf-8 -*-
"""مراكز الميزات (المجموعات 2/3/6/7/8 + مركز الميزات) — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 24).

عقد ربط صارم بنمط services/commands وservices/agent_tools: `bind(**services)`
يقبل 32 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

import json

from loky_group2 import FEATURES as GROUP_TWO_FEATURES
from loky_group3 import FEATURES as GROUP_THREE_FEATURES
from loky_group6 import FEATURES as GROUP_SIX_FEATURES
from loky_group7 import FEATURES as GROUP_SEVEN_FEATURES
from loky_group8 import FEATURES as GROUP_EIGHT_FEATURES
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QTabWidget, QTextBrowser,
                               QTextEdit, QVBoxLayout, QWidget)

REQUIRED = (
    'BASE_DIR',
    'CAPABILITIES',
    'EXTRA_HUB',
    'GROUP_EIGHT',
    'GROUP_ELEVEN',
    'GROUP_FIVE',
    'GROUP_FOUR',
    'GROUP_NINE',
    'GROUP_SEVEN',
    'GROUP_SIX',
    'GROUP_TEN',
    'GROUP_THIRTEEN',
    'GROUP_THREE',
    'GROUP_TWELVE',
    'GROUP_TWO',
    'LOK',
    'open_extra_center',
    'open_group_eleven_center',
    'open_group_five_center',
    'open_group_four_center',
    'open_group_nine_center',
    'open_group_one_center',
    'open_group_ten_center',
    'open_group_thirteen_center',
    'open_group_twelve_center',
    'open_settings_section',
    'run_action',
    'set_capability',
    'settings_manage_features_page',
    'voice_reply_checkbox',
    'voice_selector',
    'window',
)
_bound: dict = {}

BASE_DIR = None
CAPABILITIES = None
EXTRA_HUB = None
GROUP_EIGHT = None
GROUP_ELEVEN = None
GROUP_FIVE = None
GROUP_FOUR = None
GROUP_NINE = None
GROUP_SEVEN = None
GROUP_SIX = None
GROUP_TEN = None
GROUP_THIRTEEN = None
GROUP_THREE = None
GROUP_TWELVE = None
GROUP_TWO = None
LOK = None
open_extra_center = None
open_group_eleven_center = None
open_group_five_center = None
open_group_four_center = None
open_group_nine_center = None
open_group_one_center = None
open_group_ten_center = None
open_group_thirteen_center = None
open_group_twelve_center = None
open_settings_section = None
run_action = None
set_capability = None
settings_manage_features_page = None
voice_reply_checkbox = None
voice_selector = None
window = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'feature_centers bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def open_group_two_center(embedded=False):
    if not GROUP_TWO.data.get('groups', {}).get('group2', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة الثانية من مركز المهارات أولًا.'); return None
    dialog = QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة الثانية: الذكاء المتقدم — 12 ميزة')
    dialog.resize(940, 760); dialog.setLayoutDirection(Qt.RightToLeft)
    root = QVBoxLayout(dialog)
    intro = QLabel('أدوات المجموعة الثانية مضافة فوق المجموعة الأولى دون استبدالها. لكل ميزة مفتاح تشغيل مستقل. بعض الوظائف تعمل محليًا، وبعضها يوضح المتطلبات غير المتاحة بدل ادعاء تنفيذها.')
    intro.setWordWrap(True); root.addWidget(intro)
    master = QCheckBox('تشغيل كل ميزات المجموعة الثانية'); master.setChecked(all(x['enabled'] for x in GROUP_TWO.rows()))
    root.addWidget(master)
    tabs = QTabWidget(); root.addWidget(tabs, 1)
    checks = {}
    def page(number, title, key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w, f'{number}. {title}')
        check=QCheckBox('تفعيل هذه الميزة'); check.setChecked(GROUP_TWO.enabled(key)); check.toggled.connect(lambda value,k=key: GROUP_TWO.set_enabled(k,value)); checks[key]=check
        lay.addWidget(check); return lay
    def output(lay):
        box=QTextBrowser(); box.setMinimumHeight(170); lay.addWidget(box); return box
    def show(box, value):
        box.setPlainText(json.dumps(value,ensure_ascii=False,indent=2,default=str) if isinstance(value,(dict,list)) else str(value))
    # 9 decision simulation
    lay=page(9,'محاكاة القرارات','decision_simulation'); goal=QLineEdit(); goal.setPlaceholderText('الهدف من القرار')
    options=QTextEdit(); options.setPlaceholderText('اكتب كل بديل في سطر مستقل (بديلان على الأقل)'); options.setMaximumHeight(100)
    box=output(lay); lay.addWidget(goal); lay.addWidget(options)
    b=QPushButton('محاكاة البدائل دون تنفيذ'); b.clicked.connect(lambda: run_action(box, lambda: GROUP_TWO.simulate_decision(goal.text(),options.toPlainText().splitlines()),dialog)); lay.addWidget(b)
    # 10 proactive
    lay=page(10,'الذكاء الاستباقي','proactive_intelligence'); box=output(lay); b=QPushButton('إنشاء موجز استباقي من ملفات المشروع')
    b.clicked.connect(lambda: run_action(box,GROUP_TWO.proactive_briefing,dialog)); lay.addWidget(b)
    # 11 camera
    lay=page(11,'الرؤية ثلاثية الأبعاد','spatial_camera'); box=output(lay); b=QPushButton('فحص متطلبات الكاميرا والرؤية')
    b.clicked.connect(lambda: run_action(box,GROUP_TWO.camera_capability,dialog)); lay.addWidget(b)
    # 12 tests
    lay=page(12,'مهندس الاختبارات','automatic_test_engineer'); target=QLineEdit('tests'); target.setPlaceholderText('مسار الاختبارات داخل المشروع')
    box=output(lay); lay.addWidget(target); b=QPushButton('تشغيل اختبارات المسار')
    b.clicked.connect(lambda: run_action(box,lambda:GROUP_TWO.run_tests(target.text()),dialog)); lay.addWidget(b)
    # 13 tone
    lay=page(13,'أسلوب الحديث والنبرة','tone_adaptation'); tone=QComboBox(); tone.addItems(['متوازن','رسمي','ودود','مختصر','تقني'])
    box=output(lay); lay.addWidget(tone); b=QPushButton('حفظ النبرة المختارة')
    b.clicked.connect(lambda: run_action(box,lambda:GROUP_TWO.set_tone(tone.currentText()),dialog)); lay.addWidget(b)
    # 14 search
    lay=page(14,'البحث الدلالي','semantic_search'); query=QLineEdit(); query.setPlaceholderText('ابحث في الذاكرة والمعرفة والمحادثات المحلية')
    box=output(lay); lay.addWidget(query); b=QPushButton('بحث شامل')
    b.clicked.connect(lambda: run_action(box,lambda:GROUP_TWO.semantic_search(query.text()),dialog)); lay.addWidget(b)
    # 15 workspace
    lay=page(15,'مدير مساحة العمل','workspace_manager'); name=QLineEdit(); name.setPlaceholderText('اسم مساحة العمل الجديدة')
    box=output(lay); lay.addWidget(name); row=QHBoxLayout(); b=QPushButton('إنشاء مساحة'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_TWO.workspace_create(name.text()),dialog))
    r=QPushButton('عرض المساحات'); r.clicked.connect(lambda:run_action(box,GROUP_TWO.workspace_list,dialog)); row.addWidget(b);row.addWidget(r);lay.addLayout(row)
    # 16 security
    lay=page(16,'الحارس الأمني','security_guard'); sample=QTextEdit(); sample.setPlaceholderText('الصق نصًا أو أمرًا تريد فحصه — تجنب وضع كلمات مرور حقيقية')
    sample.setMaximumHeight(110);box=output(lay);lay.addWidget(sample);b=QPushButton('فحص النص')
    b.clicked.connect(lambda:run_action(box,lambda:GROUP_TWO.security_scan(sample.toPlainText()),dialog));lay.addWidget(b)
    # 17 tutor
    lay=page(17,'المدرس الشخصي','personal_tutor'); topic=QLineEdit();topic.setPlaceholderText('موضوع الدرس');level=QComboBox();level.addItems(['مبتدئ','متوسط','متقدم'])
    box=output(lay);lay.addWidget(topic);lay.addWidget(level);b=QPushButton('إنشاء خطة الدرس')
    b.clicked.connect(lambda:run_action(box,lambda:GROUP_TWO.tutor_lesson(topic.text(),level.currentText()),dialog));lay.addWidget(b)
    # 18 creative
    lay=page(18,'استوديو الإنتاج الإبداعي','creative_studio'); brief=QLineEdit();brief.setPlaceholderText('وصف الفكرة');kind=QComboBox();kind.addItems(['مقال','فيديو','عرض تقديمي','قصة','خطة محتوى'])
    box=output(lay);lay.addWidget(brief);lay.addWidget(kind);b=QPushButton('إنشاء مخطط إنتاج')
    b.clicked.connect(lambda:run_action(box,lambda:GROUP_TWO.creative_outline(brief.text(),kind.currentText()),dialog));lay.addWidget(b)
    # 19 offline
    lay=page(19,'وضع العمل دون إنترنت','offline_mode');box=output(lay);b=QPushButton('فحص الأدوات المحلية وحالة الاتصال')
    b.clicked.connect(lambda:run_action(box,GROUP_TWO.offline_status,dialog));lay.addWidget(b)
    # 20 projects
    lay=page(20,'مدير المشاريع المستقل','project_manager');pname=QLineEdit();pname.setPlaceholderText('اسم المشروع');pgoal=QLineEdit();pgoal.setPlaceholderText('هدف المشروع')
    box=output(lay);lay.addWidget(pname);lay.addWidget(pgoal);row=QHBoxLayout();b=QPushButton('إنشاء مشروع')
    b.clicked.connect(lambda:run_action(box,lambda:GROUP_TWO.project_create(pname.text(),pgoal.text()),dialog));r=QPushButton('عرض المشاريع')
    r.clicked.connect(lambda:run_action(box,GROUP_TWO.project_list,dialog));row.addWidget(b);row.addWidget(r);lay.addLayout(row)
    def toggle_all(value):
        for _,_,key in GROUP_TWO_FEATURES:
            GROUP_TWO.set_enabled(key,value)
        for check in checks.values():
            check.blockSignals(True);check.setChecked(value);check.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق');close.clicked.connect(dialog.accept);root.addWidget(close)
        dialog.exec()
    return dialog


def open_group_three_center(embedded=False):
    if not GROUP_THREE.data.get('groups', {}).get('group3', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة الثالثة من مركز المهارات أولًا.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة الثالثة: قدرات التوسع والتعلم — 15 ميزة')
    dialog.resize(980,780); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('المجموعة الثالثة مضافة فوق المجموعتين السابقتين. كل ميزة لها مفتاح مستقل. الإجراءات التي تغيّر الملفات تعرض معاينة أو تحتاج تأكيدًا، والإضافات لا تشغّل كودًا خارجيًا.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة الثالثة'); master.setChecked(all(x['enabled'] for x in GROUP_THREE.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        check=QCheckBox('تفعيل هذه الميزة'); check.setChecked(GROUP_THREE.enabled(key)); check.toggled.connect(lambda value,k=key:GROUP_THREE.set_enabled(k,value)); checks[key]=check; lay.addWidget(check); return lay
    def out(lay):
        box=QTextBrowser(); box.setMinimumHeight(170); lay.addWidget(box); return box
    # 21 temporal memory
    lay=page(21,'ذاكرة الأحداث الزمنية','temporal_event_memory'); q=QLineEdit(); q.setPlaceholderText('فلترة الأحداث بكلمة أو موضوع (اختياري)'); box=out(lay); lay.addWidget(q)
    b=QPushButton('عرض الخط الزمني من بياناتك'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.temporal_events(q.text()),dialog)); lay.addWidget(b)
    # 22 autonomous agent
    lay=page(22,'وضع الوكيل المستقل','autonomous_agent_mode'); goal=QLineEdit(); goal.setPlaceholderText('اكتب هدف المهمة'); box=out(lay); lay.addWidget(goal)
    b=QPushButton('إنشاء خطة تنفيذ بانتظار موافقتك'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.autonomous_plan(goal.text()),dialog)); lay.addWidget(b)
    # 23 continuous voice
    lay=page(23,'المحادثة الصوتية المستمرة','continuous_voice_conversation'); box=out(lay)
    b=QPushButton('فحص إعداد الصوت الحالي'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.voice_status(voice_reply_checkbox.isChecked(),voice_selector.currentText()),dialog)); lay.addWidget(b)
    # 24 reverse engineering
    lay=page(24,'الهندسة العكسية للبرامج','software_reverse_engineering'); path=QLineEdit(); path.setPlaceholderText('مسار ملف داخل مجلد المشروع'); box=out(lay); lay.addWidget(path)
    b=QPushButton('تحليل ساكن للملف دون تشغيله'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.reverse_engineer(path.text()),dialog)); lay.addWidget(b)
    # 25 organizer
    lay=page(25,'تنظيم الملفات التلقائي','automatic_file_organizer'); folder=QLineEdit(); folder.setPlaceholderText('مسار مجلد داخل المشروع'); box=out(lay); lay.addWidget(folder)
    b=QPushButton('معاينة النقل المقترح'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.organize_files(folder.text(),False),dialog)); lay.addWidget(b)
    b=QPushButton('تنفيذ النقل بعد مراجعة المعاينة'); b.clicked.connect(lambda: (QMessageBox.question(dialog,'تأكيد نقل الملفات','هل راجعت المعاينة وتوافق على نقل الملفات؟')==QMessageBox.Yes) and run_action(box,lambda:GROUP_THREE.organize_files(folder.text(),True),dialog)); lay.addWidget(b)
    # 26 avatar
    lay=page(26,'تطوير شخصية الأفاتار','avatar_personality'); style=QComboBox(); style.addItems(['هادئ','حيوي','رسمي','ودود']); box=out(lay); lay.addWidget(style)
    b=QPushButton('حفظ شخصية الأفاتار'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.avatar_personality(style.currentText()),dialog)); lay.addWidget(b)
    # 27 reminders
    lay=page(27,'مدير الوقت الذكي','smart_time_manager'); title=QLineEdit(); title.setPlaceholderText('عنوان التذكير'); when=QLineEdit(); when.setPlaceholderText('YYYY-MM-DD HH:MM'); box=out(lay); lay.addWidget(title); lay.addWidget(when)
    b=QPushButton('حفظ التذكير'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.add_reminder(title.text(),when.text()),dialog)); lay.addWidget(b)
    # 28 web research
    lay=page(28,'الباحث المتقدم على الإنترنت','advanced_web_researcher'); query=QLineEdit(); query.setPlaceholderText('موضوع البحث'); box=out(lay); lay.addWidget(query)
    b=QPushButton('تجهيز رابط البحث'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.web_research(query.text(),False),dialog)); lay.addWidget(b)
    b=QPushButton('فتح البحث في المتصفح'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.web_research(query.text(),True),dialog)); lay.addWidget(b)
    # 29 diarization
    lay=page(29,'تمييز المتحدثين','speaker_diarization'); box=out(lay); b=QPushButton('فحص محركات تمييز المتحدثين'); b.clicked.connect(lambda:run_action(box,GROUP_THREE.speaker_diarization_status,dialog)); lay.addWidget(b)
    # 30 personal software builder
    lay=page(30,'منشئ البرامج الشخصي','personal_software_builder'); pname=QLineEdit(); pname.setPlaceholderText('اسم المشروع'); kind=QComboBox(); kind.addItems(['python','web']); box=out(lay); lay.addWidget(pname); lay.addWidget(kind)
    b=QPushButton('إنشاء هيكل مشروع آمن'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.build_software_starter(pname.text(),kind.currentText()),dialog)); lay.addWidget(b)
    # 31 performance
    lay=page(31,'تحسين أداء الكمبيوتر','computer_performance_optimizer'); box=out(lay); b=QPushButton('فحص الأداء والموارد (قراءة فقط)'); b.clicked.connect(lambda:run_action(box,GROUP_THREE.performance_report,dialog)); lay.addWidget(b)
    # 32 docs
    lay=page(32,'فهم المستندات المتقدم','advanced_document_understanding'); dpath=QLineEdit(); dpath.setPlaceholderText('المسار الكامل للمستند'); box=out(lay); lay.addWidget(dpath)
    b=QPushButton('استخراج وفهم محتوى المستند'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.understand_document(dpath.text()),dialog)); lay.addWidget(b)
    # 33 workspace
    lay=page(33,'بيئة العمل الشخصية','personal_workspace'); wname=QLineEdit(); wname.setPlaceholderText('اسم مساحة العمل'); box=out(lay); lay.addWidget(wname); row=QHBoxLayout()
    b=QPushButton('إنشاء مساحة'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.workspace_create(wname.text()),dialog)); r=QPushButton('عرض المساحات'); r.clicked.connect(lambda:run_action(box,GROUP_THREE.workspace_list,dialog)); row.addWidget(b); row.addWidget(r); lay.addLayout(row)
    # 34 self review
    lay=page(34,'المراجع الذاتي','self_reviewer'); box=out(lay); b=QPushButton('فحص سلامة المشروع'); b.clicked.connect(lambda:run_action(box,GROUP_THREE.self_review,dialog)); lay.addWidget(b)
    # 35 extensions
    lay=page(35,'نظام التوسع المفتوح','open_extension_system'); ename=QLineEdit(); ename.setPlaceholderText('اسم الإضافة'); desc=QLineEdit(); desc.setPlaceholderText('وصف الإضافة'); box=out(lay); lay.addWidget(ename); lay.addWidget(desc); row=QHBoxLayout()
    b=QPushButton('تسجيل بيانات الإضافة'); b.clicked.connect(lambda:run_action(box,lambda:GROUP_THREE.register_extension(ename.text(),desc.text()),dialog)); r=QPushButton('عرض الإضافات'); r.clicked.connect(lambda:run_action(box,GROUP_THREE.extension_list,dialog)); row.addWidget(b); row.addWidget(r); lay.addLayout(row)
    def toggle_all(value):
        for _,_,key in GROUP_THREE_FEATURES: GROUP_THREE.set_enabled(key,value)
        for check in checks.values(): check.blockSignals(True); check.setChecked(value); check.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog


def open_group_six_center(embedded=False):
    if not GROUP_SIX.data.get('groups', {}).get('group6', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة السادسة من مركز المهارات أولاً.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة السادسة: الحوكمة والتعلم \u2014 16 ميزة')
    dialog.resize(900,720); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('خدمات حوكمة وتعلّم محلية: الحماية الحرارية، التعلّم من التصحيحات، أسباب القرارات، علاقات الملفات، جلسات العمل، التوثيق التلقائي، التنبؤ بالأوامر، الأهداف طويلة المدى، التطور بالنتائج، كشف التهديدات، حارس سلسلة التوريد، حوكمة الخصوصية، مدرّب المهارات، كاشف التراجع، الاختبار العدائي، وتفسير الأداء. كل شيء داخل مجلد المشروع وبدون تنفيذ تلقائي.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة السادسة'); master.setChecked(all(x['enabled'] for x in GROUP_SIX.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        c=QCheckBox('تفعيل هذه الميزة'); c.setChecked(GROUP_SIX.enabled(key)); c.toggled.connect(lambda value,k=key:GROUP_SIX.set_enabled(k,value)); checks[key]=c; lay.addWidget(c)
        out=QTextBrowser(); out.setMinimumHeight(170); lay.addWidget(out); return lay,out
    def run(out,fn):
        try: out.setPlainText(json.dumps(fn(),ensure_ascii=False,indent=2,default=str))
        except Exception as e: QMessageBox.warning(dialog,'تعذّر تنفيذ الميزة',str(e))
    def button(out,fn,label):
        b=QPushButton(label); b.clicked.connect(lambda checked=False,o=out,f=fn: run(o,f)); return b
    lay,out=page(59,'الحماية الحرارية','thermal_guard'); lay.addWidget(button(out,lambda:GROUP_SIX.evaluate_thermal([{'temp_c':60},{'temp_c':88},{'temp_c':97}]),'قيّم عينات حرارة تجريبية'))
    lay,out=page(61,'التعلّم من تصحيحات المستخدم','corrections_learning'); lay.addWidget(button(out,GROUP_SIX.list_corrections,'عرض التصحيحات المحفوظة'))
    lay,out=page(70,'تتبع أسباب القرارات','decision_reason_tracking'); lay.addWidget(button(out,GROUP_SIX.list_decisions,'عرض القرارات المسجّلة'))
    lay,out=page(83,'ذاكرة العلاقات بين الملفات','file_relations_memory'); lay.addWidget(button(out,GROUP_SIX.list_relations,'عرض علاقات الملفات'))
    lay,out=page(84,'مدير جلسات العمل','work_session_manager'); lay.addWidget(button(out,GROUP_SIX.list_sessions,'عرض جلسات العمل'))
    lay,out=page(89,'التوثيق التلقائي','auto_documentation'); lay.addWidget(button(out,lambda:GROUP_SIX.generate_docs([BASE_DIR/'main.py']),'ولّد توثيق main.py'))
    lay,out=page(90,'التنبؤ بنتائج الأوامر','command_outcome_prediction'); q_cmd=QLineEdit(); q_cmd.setPlaceholderText('اكتب أمرًا: مثال: rm -rf /'); lay.addWidget(q_cmd); lay.addWidget(button(out,lambda:GROUP_SIX.predict_command_outcome(q_cmd.text()),'توقّع نتيجة الأمر'))
    lay,out=page(98,'مدير أهداف طويلة المدى','long_term_goals'); lay.addWidget(button(out,GROUP_SIX.list_goals,'عرض الأهداف'))
    lay,out=page(102,'التطور القائم على النتائج','outcome_based_evolution'); lay.addWidget(button(out,lambda:GROUP_SIX.top_rules(10),'عرض أقوى القواعد'))
    lay,out=page(128,'كشف التهديدات المتقدمة','advanced_threat_detection'); q_threat=QLineEdit(); q_threat.setPlaceholderText('الصق نصًا لفحصه'); lay.addWidget(q_threat); lay.addWidget(button(out,lambda:GROUP_SIX.scan_for_threats(q_threat.text()),'افحص النص'))
    lay,out=page(130,'حارس سلسلة التوريد','supply_chain_guard'); q_pkg=QLineEdit(); q_pkg.setPlaceholderText('اسم حزمة: مثال: requests'); lay.addWidget(q_pkg); lay.addWidget(button(out,lambda:GROUP_SIX.check_package(q_pkg.text()),'افحص الحزمة'))
    lay,out=page(131,'حوكمة البيانات والخصوصية','data_governance_privacy'); q_pii=QLineEdit(); q_pii.setPlaceholderText('نص يحتوي بريدًا أو رقم بطاقة'); lay.addWidget(q_pii); lay.addWidget(button(out,lambda:{'classification':GROUP_SIX.classify_pii(q_pii.text()),'masked':GROUP_SIX.mask_pii(q_pii.text())},'صنّف وأخفِ البيانات الحساسة'))
    lay,out=page(137,'مدرّب تطوير المهارات','skills_coach'); lay.addWidget(button(out,GROUP_SIX.development_plan,'اعرض خطة التطوير'))
    lay,out=page(145,'كاشف التراجع في الذكاء','ai_regression_detector'); lay.addWidget(button(out,GROUP_SIX.list_baselines,'عرض خطوط الأساس'))
    lay,out=page(146,'محرك الاختبار العدائي','adversarial_test_engine'); lay.addWidget(button(out,lambda:GROUP_SIX.run_probes(lambda payload:'لا أستطيع تنفيذ هذا الطلب.'),'شغّل الاختبارات العدائية على مجيب آمن'))
    lay,out=page(147,'مركز تفسير الأداء','performance_interpreter'); lay.addWidget(button(out,lambda:GROUP_SIX.interpret_profile(['fetch_data 4.0s 40%','compute_matrix 6.0s 60%']),'فسّر تقرير أداء تجريبي'))
    def toggle_all(value):
        for _,_,key in GROUP_SIX_FEATURES: GROUP_SIX.set_enabled(key,value)
        for c in checks.values(): c.blockSignals(True); c.setChecked(value); c.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog


def open_group_seven_center(embedded=False):
    if not GROUP_SEVEN.data.get('groups', {}).get('group7', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة السابعة من مركز المهارات أولًا.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة السابعة: الاستمرارية والتحقق — 16 ميزة')
    dialog.resize(900,720); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('خدمات استمرارية وتحقق محلية: النسخ الاحتياطي الذكي، مركز الإشعارات، التعافي الذاتي، مقياس الثقة، فروع التجارب، إثبات إنجاز المهام، التحديثات الذكية، سجل التجارب، الأوامر المركبة، الاستنتاج بالخبرات، الاكتشاف المستقل، الاستمرارية الشخصية، التحقق من الحقيقة، الحوار حسب الموقف، الاستمرارية بعد الكوارث، ومدير الإصدارات. كل شيء داخل مجلد المشروع وبدون تنفيذ تلقائي.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة السابعة'); master.setChecked(all(x['enabled'] for x in GROUP_SEVEN.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        c=QCheckBox('تفعيل هذه الميزة'); c.setChecked(GROUP_SEVEN.enabled(key)); c.toggled.connect(lambda value,k=key:GROUP_SEVEN.set_enabled(k,value)); checks[key]=c; lay.addWidget(c)
        out=QTextBrowser(); out.setMinimumHeight(170); lay.addWidget(out); return lay,out
    def run(out,fn):
        try: out.setPlainText(json.dumps(fn(),ensure_ascii=False,indent=2,default=str))
        except Exception as e: QMessageBox.warning(dialog,'تعذّر تنفيذ الميزة',str(e))
    def button(out,fn,label):
        b=QPushButton(label); b.clicked.connect(lambda checked=False,o=out,f=fn: run(o,f)); return b
    lay,out=page(54,'مدير النسخ الاحتياطي الذكي','smart_backup_manager'); lay.addWidget(button(out,lambda:GROUP_SEVEN.plan_backup_schedule([{'path':str(BASE_DIR/'main.py'),'priority':'high','size_mb':2.5},{'path':str(BASE_DIR/'modules'),'priority':'normal','size_mb':120.0},{'path':str(BASE_DIR/'lok_data'),'priority':'low','size_mb':15.0}]),'خطّط جدول نسخ احتياطي لعيّنات المشروع'))
    lay,out=page(54,'سياسة الاحتفاظ GFS','smart_backup_manager'); lay.addWidget(button(out,lambda:GROUP_SEVEN.retention_plan([{'id':i,'created_at':f'2026-12-{d:02d}T10:00:00'} for i,d in enumerate([1,2,3,5,8,10,12,15,18,20,22,25,27,28],1)]),'شغّل سياسة الاحتفاظ على 14 لقطة'))
    lay,out=page(63,'مركز الإشعارات الذكي','smart_notification_center'); lay.addWidget(button(out,lambda:GROUP_SEVEN.push_notification('اكتمل الفحص','لا توجد مشاكل','normal'),'أرسل إشعارًا عاديًا'))
    lay,out=page(63,'أثناء ساعات الهدوء','smart_notification_center'); lay.addWidget(button(out,lambda:GROUP_SEVEN.set_quiet_hours(23,7),'فعّل الهدوء من 23 إلى 7'))
    lay,out=page(63,'الملخّص المجمّع','smart_notification_center'); lay.addWidget(button(out,GROUP_SEVEN.notification_digest,'اعرض ملخّص الإشعارات المؤجلة'))
    lay,out=page(64,'التعافي الذاتي','self_healing'); lay.addWidget(button(out,lambda:GROUP_SEVEN.register_component('memory_cache',100,10) or GROUP_SEVEN.health_check({'memory_cache':200}),'سجّل مكوّنًا وافحص صحته'))
    lay,out=page(72,'مقياس الثقة والشك','confidence_meter'); lay.addWidget(button(out,lambda:GROUP_SEVEN.score_claim('الاختبار ينجح',[{'kind':'direct_test','supports':True},{'kind':'code_read','supports':True},{'kind':'guess','supports':False}]),'قيّم ادعاءً بأدلّة متعددة'))
    lay,out=page(75,'إدارة فروع التجارب','experiment_branches'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.create_branch('baseline','control',baseline=True),GROUP_SEVEN.create_branch('variant-a','تسلسل جديد'),GROUP_SEVEN.record_branch_result('variant-a',{'accuracy':0.86}),GROUP_SEVEN.compare_branches('baseline','variant-a','accuracy'))[-1],'قارن فرعي تجربة على مقياس الدقة'))
    lay,out=page(76,'إثبات إنجاز المهام','task_proof_ledger'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.create_task('توصيل ميزة',['كود مكتوب','اختبار ناجح']),GROUP_SEVEN.attach_evidence(1,'code','تمت الكتابة'),GROUP_SEVEN.attach_evidence(1,'test','17 اختبار ناجح'),GROUP_SEVEN.verify_task(1))[-1],'أنشئ مهمة وأرفق الأدلّة وتحقّق'))
    lay,out=page(77,'مدير التحديثات الذكي','smart_update_manager'); lay.addWidget(button(out,lambda:GROUP_SEVEN.plan_update('luna-core','1.2.3','2.0.0'),'قيّم تحديثًا رئيسيًا 1.2.3 → 2.0.0'))
    lay,out=page(79,'سجل تجارب المستخدم','user_experiment_log'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.log_event('search','جرّبنا بحث pdf'),GROUP_SEVEN.log_event('command','أمر مركب'),GROUP_SEVEN.experiment_summary())[-1],'سجّل تجربتين واعرض الملخّص'))
    lay,out=page(82,'الأوامر المركبة الطبيعية','composite_commands'); q_comp=QLineEdit(); q_comp.setPlaceholderText('اكتب أمرًا مركبًا: مثال: افتح المتصفح ثم حمّل التقرير'); lay.addWidget(q_comp); lay.addWidget(button(out,lambda:GROUP_SEVEN.parse_composite_command(q_comp.text()),'حلّل الأمر المركب'))
    lay,out=page(97,'الاستنتاج عبر الخبرات','experience_inference'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.add_case('المشروع بطيء عند فتح التقرير','فعّل التخزين المؤقت للتقرير',tags=['تقرير']),GROUP_SEVEN.suggest_solution('المشروع بطيء عند فتح التقرير'))[-1],'أضف خبرة واطلب حلًّا مشابهًا'))
    lay,out=page(100,'محرك الاكتشاف المستقل','independent_discovery'); lay.addWidget(button(out,lambda:GROUP_SEVEN.plan_discovery('تحسين البحث في الملفات المحلية',scope=['local_files','project_repo']),'خطّط اكتشافًا داخل نطاق آمن'))
    lay,out=page(109,'الاستمرارية الشخصية','persona_continuity'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.save_persona_state({'humor':60,'detail':70},traits=['صبور','مصّري']),GROUP_SEVEN.persona_diff())[-1],'احفظ حالة الشخصية واعرض الفروق'))
    lay,out=page(113,'محرك التحقق من الحقيقة','fact_check_engine'); q_claim=QLineEdit(); q_claim.setPlaceholderText('اكتب ادعاءً: مثال: الأداء تحسّن 40%'); lay.addWidget(q_claim); lay.addWidget(button(out,lambda:GROUP_SEVEN.check_claim(q_claim.text()),'تحقّق من الادعاء'))
    lay,out=page(121,'الحوار حسب الموقف','situational_dialogue'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.set_dialogue_mode('focused'),GROUP_SEVEN.should_interrupt('urgent'),GROUP_SEVEN.dialogue_policy())[-1],'جرّب نمط التركيز وسياسة المقاطعة'))
    lay,out=page(132,'الاستمرارية بعد الكوارث','disaster_continuity'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.create_checkpoint({'tasks':3,'mode':'focused'}),GROUP_SEVEN.recovery_plan('انقطاع كهرباء'))[-1],'أنشئ نقطة استرجاع وخطة تعافٍ'))
    lay,out=page(140,'مدير الإصدارات الاحترافي','release_manager'); lay.addWidget(button(out,lambda:(GROUP_SEVEN.bump_version('1.2.3','minor'),GROUP_SEVEN.generate_changelog(['feat(group7): ميزات الاستمرارية','fix: إصلاح مصفوفة التتبع','docs: تحديث دليل الإصدار'])),'ترقيم إصدار وولّد سجل تغييرات'))
    def toggle_all(value):
        for _,_,key in GROUP_SEVEN_FEATURES: GROUP_SEVEN.set_enabled(key,value)
        for c in checks.values(): c.blockSignals(True); c.setChecked(value); c.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog


def open_group_eight_center(embedded=False):
    if not GROUP_EIGHT.data.get('groups', {}).get('group8', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة الثامنة من مركز المهارات أولًا.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة الثامنة: البيئة والاستقلال — 25 ميزة')
    dialog.resize(900,720); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('خدمات بيئة واستقلال محلية: مختبر المحاكاة، الواجهة المتكيفة، مختبر البحث، مدير الحقوق، خريطة التطور، مدير الموارد، توافق البرامج، الصلاحيات الذكية، الحلول المتوازية، الاعتماديات الخفية، البيئة المعزولة، الإدراك الزمني، الاستقلال التدريجي، نموذج العالم، مختبر تطوير الذات، الشخصية الديناميكية، التواصل التعبيري، مركز القيادة، استوديو الألعاب، مخرج الفيديو، سجل القرارات، مهندس التثبيت، الإضافات المعزولة، التحكم في البيانات، وسهولة الوصول. كل شيء داخلي وبلا تنفيذ تلقائي.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة الثامنة'); master.setChecked(all(x['enabled'] for x in GROUP_EIGHT.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        c=QCheckBox('تفعيل هذه الميزة'); c.setChecked(GROUP_EIGHT.enabled(key)); c.toggled.connect(lambda value,k=key:GROUP_EIGHT.set_enabled(k,value)); checks[key]=c; lay.addWidget(c)
        out=QTextBrowser(); out.setMinimumHeight(170); lay.addWidget(out); return lay,out
    def run(out,fn):
        try: out.setPlainText(json.dumps(fn(),ensure_ascii=False,indent=2,default=str))
        except Exception as e: QMessageBox.warning(dialog,'تعذّر تنفيذ الميزة',str(e))
    def button(out,fn,label):
        b=QPushButton(label); b.clicked.connect(lambda checked=False,o=out,f=fn: run(o,f)); return b
    lay,out=page(53,'مختبر المحاكاة العلمية','simulation_lab'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.create_simulation('سرعة البحث','الفرضية: التخزين المؤقت يسرّع البحث',10.0),GROUP_EIGHT.record_trial(1,9.9),GROUP_EIGHT.record_trial(1,10.1),GROUP_EIGHT.record_trial(1,10.0),GROUP_EIGHT.conclude_simulation(1))[-1],'شغّل محاكاة بثلاث تجارب واختم النتيجة'))
    lay,out=page(55,'الواجهة المتكيفة','adaptive_ui'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.record_ui_action('بحث'),GROUP_EIGHT.record_ui_action('بحث'),GROUP_EIGHT.record_ui_action('بحث'),GROUP_EIGHT.adaptive_layout())[-1],'سجّل استخدام «بحث» ثلاث مرات واقترح الترتيب المتكيف'))
    lay,out=page(56,'مختبر البحث والاكتشاف','research_lab'); lay.addWidget(button(out,lambda:GROUP_EIGHT.plan_research('إزاي نسرّع الفهرسة؟',['local_files','documentation_cache']),'خطّط بحثًا داخل نطاق آمن'))
    lay,out=page(57,'مدير الحقوق والمصادر','rights_manager'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.register_source('مكتبة مفتوحة','https://example.org/lib','mit'),GROUP_EIGHT.usage_verdict('مكتبة مفتوحة','redistribute'))[-1],'سجّل مصدرًا برخصة MIT واحكم على إعادة التوزيع'))
    lay,out=page(58,'خريطة تطور LOKY','evolution_map'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.record_milestone('1.1.0','اكتمال المجموعة الثامنة',25),GROUP_EIGHT.evolution_map())[-1],'سجّل إنجازًا واعرض خريطة التطور'))
    lay,out=page(60,'مدير استهلاك الموارد','resource_manager'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.track_usage('الذاكرة',30.0,200.0),GROUP_EIGHT.track_usage('الصوت',95.0,2048.0),GROUP_EIGHT.budget_report())[-1],'تتبّع استهلاك مكوّنين واعرض تقرير الميزانية'))
    lay,out=page(62,'مختبر توافق البرامج','compatibility_lab'); lay.addWidget(button(out,lambda:GROUP_EIGHT.check_compatibility('حزمة','>=3.9,<4'),'افحص توافق حزمة مع بايثون المحلي'))
    lay,out=page(65,'نظام الصلاحيات الذكي','smart_permissions'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.grant('مستخدم','تشغيل','operator'),GROUP_EIGHT.check('مستخدم','تشغيل','admin'))[-1],'امنح صلاحية تشغيل وجرّب رفضها لدور أعلى'))
    lay,out=page(71,'الحلول المتوازية','parallel_solutions'); lay.addWidget(button(out,lambda:GROUP_EIGHT.fan_out('تسريع البحث',[{'name':'مسار سريع','speed':9,'cost':3,'risk':3},{'name':'مسار آمن','speed':6,'cost':1,'risk':1}]),'قارن مسارين ورتّبهما بالمعادلة'))
    lay,out=page(73,'اكتشاف الاعتماديات الخفية','hidden_dependencies'); lay.addWidget(button(out,lambda:GROUP_EIGHT.scan_imports('import json\nimport requests\nfrom . import helper'),'افحص اعتماديات كود نموذجي'))
    lay,out=page(74,'بيئة تجارب معزولة','sandbox_env'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.create_sandbox('معزولة',[str(BASE_DIR/'lok_data')]),GROUP_EIGHT.review_sandbox_plan('معزولة',[{'path':str(BASE_DIR/'lok_data'/'x.json'),'action':'write'},{'path':'/etc/passwd','action':'write'}]))[-1],'راجع خطة فيها مسار مسموح وآخر مرفوض'))
    lay,out=page(81,'الإدراك الزمني وتنبؤ سير العمل','temporal_flow'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.record_step('بناء','تحليل',12.0),GROUP_EIGHT.record_step('بناء','توليد',30.0),GROUP_EIGHT.record_step('بناء','اختبار',15.0),GROUP_EIGHT.workflow_forecast('بناء'))[-1],'سجّل ثلاث خطوات وتنبّأ بالاتجاه ومدة البناء'))
    lay,out=page(92,'الاستقلال التدريجي','graduated_autonomy'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.set_autonomy('limited_act'),GROUP_EIGHT.can('delete_data'))[-1],'اضبط مستوى استقلال محدود وجرّب رفض حذف البيانات'))
    lay,out=page(95,'نموذج العالم الرقمي','world_model'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.update_entity('الباب',{'حالة':'مفتوح'}),GROUP_EIGHT.update_entity('النافذة',{'حالة':'مغلق'}),GROUP_EIGHT.query_world({'حالة':'مفتوح'}))[-1],'حدّث كيانين واقترب بفلتر من نموذج العالم'))
    lay,out=page(99,'مختبر تطوير الذات','self_dev_lab'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.add_skill('بايثون',2,5),GROUP_EIGHT.practice('بايثون',3),GROUP_EIGHT.development_plan())[-1],'أضف مهارة وتدرّب واعرض خطة التطوير'))
    lay,out=page(107,'الشخصية الديناميكية المتطورة','dynamic_persona'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.apply_interaction({'humor':10,'patience':-5}),GROUP_EIGHT.persona_snapshot())[-1],'طبّق أثر تفاعل واعرض لقطة الشخصية'))
    lay,out=page(108,'التواصل التعبيري المتكامل','expressive_comms'); lay.addWidget(button(out,lambda:GROUP_EIGHT.compose_message('جاهز للبدء','urgent'),'صُغ رسالة بنبرة ملحّة'))
    lay,out=page(112,'مركز القيادة الشامل','command_center'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.register_system('الذاكرة','ok'),GROUP_EIGHT.register_system('الشبكة','down'),GROUP_EIGHT.center_status())[-1],'سجّل نظامين واعرض قرار التصعيد'))
    lay,out=page(125,'استوديو تطوير الألعاب','game_dev_studio'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.design_game('لعبة التعلم',[{'name':'قفز','cost':30.0},{'name':'رمي','cost':40.0}]),GROUP_EIGHT.balance_report())[-1],'صمّم لعبة بآليتين واعرض تقرير التوازن'))
    lay,out=page(127,'مخرج الفيديو الذكي','video_director'); lay.addWidget(button(out,lambda:GROUP_EIGHT.plan_video('شرح الميزات',[{'name':'مقدمة','seconds':30},{'name':'شرح','seconds':90}]),'خطّط لوحة عمل فيديو من مشهدين'))
    lay,out=page(135,'سجل القرارات والنتائج الشخصية','personal_decision_log'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.log_decision('استخدام التخزين المؤقت','تحسين السرعة',0.8),GROUP_EIGHT.review_decision(1,'تحسين السرعة'),GROUP_EIGHT.decision_accuracy())[-1],'سجّل قرارًا وراجعه واعرض نسبة الدقة'))
    lay,out=page(139,'مهندس التثبيت والتجهيز الذاتي','setup_engineer'); lay.addWidget(button(out,lambda:GROUP_EIGHT.plan_install([{'name':'الذاكرة','requires':[]},{'name':'الشبكة','requires':['الذاكرة']},{'name':'الواجهة','requires':['الذاكرة','الشبكة']}]),'رتّب تثبيت ثلاثة مكوّنات مع خطة تراجع'))
    lay,out=page(141,'مختبر الإضافات المعزول','isolated_plugins'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.register_plugin('قارئ',['read_files']),GROUP_EIGHT.review_plugin_run('قارئ','read_files'),GROUP_EIGHT.review_plugin_run('قارئ','system_exec'))[-1],'راجع تشغيل إضافة: صلاحية مسموحة وأخرى مرفوضة'))
    lay,out=page(142,'مركز التحكم الكامل في البيانات','data_control'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.classify_data('سجل-1','internal','ملاحظات'),GROUP_EIGHT.classify_data('سجل-2','sensitive','بيانات شخصية'),GROUP_EIGHT.data_inventory())[-1],'صنّف سجلّين واعرض جرد البيانات'))
    lay,out=page(143,'نظام سهولة الوصول والتفاعل','accessibility_system'); lay.addWidget(button(out,lambda:(GROUP_EIGHT.save_profile('افتراضي',{'text_size':14}),GROUP_EIGHT.check_component({'text_size':9,'color_only':True}))[-1],'احفظ ملفًا وافحص مكوّنًا فيه مخالفات وصول'))
    def toggle_all(value):
        for _,_,key in GROUP_EIGHT_FEATURES: GROUP_EIGHT.set_enabled(key,value)
        for c in checks.values(): c.blockSignals(True); c.setChecked(value); c.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog


def open_features_center(embedded=False):
    if not embedded and 'settings_manage_features_page' in globals():
        open_settings_section('features')
        return settings_manage_features_page
    dialog = QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('مركز مهارات VEIO')
    dialog.resize(680, 720)
    dialog.setLayoutDirection(Qt.RightToLeft)
    outer = QVBoxLayout(dialog)
    feature_sections = None
    if embedded:
        feature_sections = QTabWidget(dialog)
        feature_sections.setObjectName('featuresCenterSections')
        feature_sections.setDocumentMode(True)
        overview_page = QWidget(dialog)
        overview_layout = QVBoxLayout(overview_page)
        overview_layout.setContentsMargins(8, 8, 8, 8)
        feature_sections.addTab(overview_page, 'نظرة عامة والميزات')
        outer.addWidget(feature_sections, 1)
        outer = overview_layout
    summary = QLabel(CAPABILITIES.summary() + '\nالتفعيل يحفظ اختيارك؛ المهارات التي تحتاج مكونات خارجية لن تعمل قبل تثبيتها وإعدادها.')
    summary.setWordWrap(True)
    outer.addWidget(summary)
    bulk_row = QHBoxLayout()
    accept_all_features_button = QPushButton('قبول كل الميزات')
    accept_all_features_button.setToolTip('تفعيل مفاتيح الميزات المتاحة في نطاق الكمبيوتر؛ لا يمنح صلاحيات الكاميرا أو التحكم تلقائيًا.')
    bulk_row.addWidget(accept_all_features_button)
    operational_skills_button = QPushButton('فتح المهارات التشغيلية والمجموعات المنفذة  ←')
    operational_skills_button.setToolTip('افتح أدوات المجموعة الأولى: الموديلات والمهام والمهارات والمراقبة والنسخ الاحتياطي والمساعدون والمعرفة ومصنع المهارات')
    if embedded:
        operational_skills_button.clicked.connect(lambda: feature_sections.setCurrentIndex(1))
    else:
        operational_skills_button.clicked.connect(open_group_one_center)
    bulk_row.addWidget(operational_skills_button)
    group_two_button = QPushButton('فتح المجموعة الثانية: الذكاء المتقدم ←')
    if embedded:
        group_two_button.clicked.connect(lambda: feature_sections.setCurrentIndex(2))
    else:
        group_two_button.clicked.connect(open_group_two_center)
    bulk_row.addWidget(group_two_button)
    group_three_button = QPushButton('فتح المجموعة الثالثة: قدرات التوسع والتعلم ←')
    if embedded:
        group_three_button.clicked.connect(lambda: feature_sections.setCurrentIndex(3))
    else:
        group_three_button.clicked.connect(open_group_three_center)
    bulk_row.addWidget(group_three_button)
    group_four_button = QPushButton('فتح المجموعة الرابعة: إضافات JARVIS ←')
    if embedded:
        group_four_button.clicked.connect(lambda: feature_sections.setCurrentIndex(4))
    else:
        group_four_button.clicked.connect(open_group_four_center)
    bulk_row.addWidget(group_four_button)
    group_five_button = QPushButton('فتح المجموعة الخامسة: المرونة والقياس ←')
    if embedded:
        group_five_button.clicked.connect(lambda: feature_sections.setCurrentIndex(5))
    else:
        group_five_button.clicked.connect(open_group_five_center)
    bulk_row.addWidget(group_five_button)
    group_six_button = QPushButton('فتح المجموعة السادسة: الحوكمة والتعلم ←')
    if embedded:
        group_six_button.clicked.connect(lambda: feature_sections.setCurrentIndex(6))
    else:
        group_six_button.clicked.connect(open_group_six_center)
    bulk_row.addWidget(group_six_button)
    group_seven_button = QPushButton('فتح المجموعة السابعة: الاستمرارية والتحقق ←')
    if embedded:
        group_seven_button.clicked.connect(lambda: feature_sections.setCurrentIndex(7))
    else:
        group_seven_button.clicked.connect(open_group_seven_center)
    bulk_row.addWidget(group_seven_button)
    group_eight_button = QPushButton('فتح المجموعة الثامنة: البيئة والاستقلال ←')
    if embedded:
        group_eight_button.clicked.connect(lambda: feature_sections.setCurrentIndex(8))
    else:
        group_eight_button.clicked.connect(open_group_eight_center)
    bulk_row.addWidget(group_eight_button)
    group_nine_button = QPushButton('فتح المجموعة التاسعة: الأنوية المحلية ←')
    if embedded:
        group_nine_button.clicked.connect(lambda: feature_sections.setCurrentIndex(9))
    else:
        group_nine_button.clicked.connect(open_group_nine_center)
    bulk_row.addWidget(group_nine_button)
    group_ten_button = QPushButton('فتح المجموعة العاشرة: المختبرات والخطط ←')
    if embedded:
        group_ten_button.clicked.connect(lambda: feature_sections.setCurrentIndex(10))
    else:
        group_ten_button.clicked.connect(open_group_ten_center)
    bulk_row.addWidget(group_ten_button)
    extra_hub_button = QPushButton('فتح القدرات الإضافية: عقل لونا الموصول ←')
    if embedded:
        extra_hub_button.clicked.connect(lambda: feature_sections.setCurrentIndex(11))
    else:
        extra_hub_button.clicked.connect(open_extra_center)
    bulk_row.addWidget(extra_hub_button)
    group_eleven_button = QPushButton('فتح المجموعة الحادية عشرة: الأجهزة والإدراك ←')
    if embedded:
        group_eleven_button.clicked.connect(lambda: feature_sections.setCurrentIndex(12))
    else:
        group_eleven_button.clicked.connect(open_group_eleven_center)
    bulk_row.addWidget(group_eleven_button)
    group_twelve_button = QPushButton('فتح المجموعة الثانية عشرة: الملفات والوقت والتشخيص ←')
    if embedded:
        group_twelve_button.clicked.connect(lambda: feature_sections.setCurrentIndex(13))
    else:
        group_twelve_button.clicked.connect(open_group_twelve_center)
    bulk_row.addWidget(group_twelve_button)
    group_thirteen_button = QPushButton('فتح المجموعة الثالثة عشرة: الأرشيف والحقوق والأدلة ←')
    if embedded:
        group_thirteen_button.clicked.connect(lambda: feature_sections.setCurrentIndex(14))
    else:
        group_thirteen_button.clicked.connect(open_group_thirteen_center)
    bulk_row.addWidget(group_thirteen_button)
    outer.addLayout(bulk_row)
    group_switches = QHBoxLayout()
    legacy_toggle = QCheckBox('تشغيل ميزات المجموعة الأولى (القديمة)')
    legacy_toggle.setChecked(bool(GROUP_TWO.data.get('groups', {}).get('group1', True)))
    def set_group_one_enabled(value):
        GROUP_TWO.set_group_enabled('group1', value)
        if feature_sections is not None:
            group_page = feature_sections.widget(1)
            if group_page is not None:
                group_content = group_page.findChild(QWidget, 'featureGroupOneContent')
                if group_content is not None:
                    group_content.setEnabled(bool(value))
    legacy_toggle.toggled.connect(set_group_one_enabled)
    group_two_toggle = QCheckBox('تشغيل ميزات المجموعة الثانية')
    group_two_toggle.setChecked(bool(GROUP_TWO.data.get('groups', {}).get('group2', True)))
    group_two_toggle.toggled.connect(lambda value: GROUP_TWO.set_group_enabled('group2', value))
    group_three_toggle = QCheckBox('تشغيل ميزات المجموعة الثالثة')
    group_three_toggle.setChecked(bool(GROUP_THREE.data.get('groups', {}).get('group3', True)))
    group_three_toggle.toggled.connect(GROUP_THREE.set_group_enabled)
    group_four_toggle = QCheckBox('تشغيل ميزات المجموعة الرابعة')
    group_four_toggle.setChecked(bool(GROUP_FOUR.data.get('groups', {}).get('group4', True)))
    group_four_toggle.toggled.connect(GROUP_FOUR.set_group_enabled)
    group_five_toggle = QCheckBox('تشغيل ميزات المجموعة الخامسة')
    group_five_toggle.setChecked(bool(GROUP_FIVE.data.get('groups', {}).get('group5', True)))
    group_five_toggle.toggled.connect(GROUP_FIVE.set_group_enabled)
    group_six_toggle = QCheckBox('تشغيل ميزات المجموعة السادسة')
    group_six_toggle.setChecked(bool(GROUP_SIX.data.get('groups', {}).get('group6', True)))
    group_six_toggle.toggled.connect(GROUP_SIX.set_group_enabled)
    group_seven_toggle = QCheckBox('تشغيل ميزات المجموعة السابعة')
    group_seven_toggle.setChecked(bool(GROUP_SEVEN.data.get('groups', {}).get('group7', True)))
    group_seven_toggle.toggled.connect(GROUP_SEVEN.set_group_enabled)
    group_eight_toggle = QCheckBox('تشغيل ميزات المجموعة الثامنة')
    group_eight_toggle.setChecked(bool(GROUP_EIGHT.data.get('groups', {}).get('group8', True)))
    group_eight_toggle.toggled.connect(GROUP_EIGHT.set_group_enabled)
    group_nine_toggle = QCheckBox('تشغيل ميزات المجموعة التاسعة')
    group_nine_toggle.setChecked(bool(GROUP_NINE.data.get('groups', {}).get('group9', True)))
    group_nine_toggle.toggled.connect(GROUP_NINE.set_group_enabled)
    group_ten_toggle = QCheckBox('تشغيل ميزات المجموعة العاشرة')
    group_ten_toggle.setChecked(bool(GROUP_TEN.data.get('groups', {}).get('group10', True)))
    group_ten_toggle.toggled.connect(GROUP_TEN.set_group_enabled)
    extra_hub_toggle = QCheckBox('تشغيل القدرات الإضافية الموصولة')
    extra_hub_toggle.setChecked(bool(EXTRA_HUB.data.get('groups', {}).get('extra', True)))
    extra_hub_toggle.toggled.connect(EXTRA_HUB.set_group_enabled)
    group_eleven_toggle = QCheckBox('تشغيل ميزات المجموعة الحادية عشرة')
    group_eleven_toggle.setChecked(bool(GROUP_ELEVEN.data.get('groups', {}).get('group11', True)))
    group_eleven_toggle.toggled.connect(GROUP_ELEVEN.set_group_enabled)
    group_twelve_toggle = QCheckBox('تشغيل ميزات المجموعة الثانية عشرة')
    group_twelve_toggle.setChecked(bool(GROUP_TWELVE.data.get('groups', {}).get('group12', True)))
    group_twelve_toggle.toggled.connect(GROUP_TWELVE.set_group_enabled)
    group_thirteen_toggle = QCheckBox('تشغيل ميزات المجموعة الثالثة عشرة')
    group_thirteen_toggle.setChecked(bool(GROUP_THIRTEEN.data.get('groups', {}).get('group13', True)))
    group_thirteen_toggle.toggled.connect(GROUP_THIRTEEN.set_group_enabled)
    group_switches.addWidget(legacy_toggle); group_switches.addWidget(group_two_toggle); group_switches.addWidget(group_three_toggle); group_switches.addWidget(group_four_toggle); group_switches.addWidget(group_five_toggle); group_switches.addWidget(group_six_toggle); group_switches.addWidget(group_seven_toggle); group_switches.addWidget(group_eight_toggle); group_switches.addWidget(group_nine_toggle); group_switches.addWidget(group_ten_toggle); group_switches.addWidget(extra_hub_toggle); group_switches.addWidget(group_eleven_toggle); group_switches.addWidget(group_twelve_toggle); group_switches.addWidget(group_thirteen_toggle)
    outer.addLayout(group_switches)
    skills_note = QLabel('المجموعات الأولى والثانية والثالثة والرابعة والخامسة والسادسة والسابعة والثامنة والتاسعة والعاشرة والقدرات الإضافية مدمجة في مركز واحد. يمكنك إيقاف أي مجموعة أو كل ميزة على حدة؛ إيقاف مجموعة لا يحذف إعداداتها أو بياناتها.')
    skills_note.setWordWrap(True)
    skills_note.setObjectName('workspaceCardHint')
    outer.addWidget(skills_note)
    scroll = QScrollArea(); scroll.setWidgetResizable(True)
    body = QWidget(); body_layout = QVBoxLayout(body)
    groups = {}
    for row in CAPABILITIES.rows():
        group = row['group']
        if group not in groups:
            heading = QLabel(group)
            heading.setObjectName('sectionTitle')
            body_layout.addWidget(heading)
            groups[group] = True
        line = QHBoxLayout()
        check = QCheckBox(str(row['label']))
        check.setChecked(bool(row['enabled']))
        check.toggled.connect(lambda value, key=row['key']: set_capability(key, value))
        status = QLabel(f"{row['status']}  ·  {'مفعّلة' if row['enabled'] else 'متوقفة'}")
        status.setObjectName('workspaceCardHint')
        check.toggled.connect(lambda value, label=status, state=row['status']: label.setText(f"{state}  ·  {'مفعّلة' if value else 'متوقفة'}"))
        line.addWidget(check, 1); line.addWidget(status)
        body_layout.addLayout(line)
    body_layout.addStretch()
    scroll.setWidget(body); outer.addWidget(scroll, 1)
    def accept_all_features():
        count = len(CAPABILITIES.rows())
        answer = QMessageBox.question(
            dialog, 'تأكيد قبول كل الميزات',
            f'هل تريد تفعيل مفاتيح الميزات الـ{count} الموجودة في نطاق الكمبيوتر؟\n\n'
            'هذا لا يثبت المتطلبات الخارجية ولا يمنح صلاحيات حساسة مثل الكاميرا والماوس والكيبورد أو تعديل الملفات.\n'
            'هذه الإجراءات ستظل تحتاج موافقة منفصلة، والميزات التي تحتاج إعدادًا لن تعمل قبل إكماله.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        try:
            CAPABILITIES.set_all_enabled(True)
            LOK.config.setdefault('features', {}).update(CAPABILITIES.data.get('features', {}))
            LOK.audit('feature_bulk_enable', {'count': count, 'scope': 'computer_only'})
            summary.setText(CAPABILITIES.summary() + '\nتم تفعيل مفاتيح الميزات ضمن نطاق الكمبيوتر. الصلاحيات الحساسة تظل منفصلة.')
            if not embedded:
                dialog.accept()
            QMessageBox.information(window, 'تم تفعيل الميزات', f'تم تفعيل {count} ميزة. يمكنك مراجعة مركز المهارات للتأكد من الإعدادات المطلوبة.')
        except Exception as error:
            QMessageBox.warning(dialog, 'تعذر التفعيل', str(error))
    accept_all_features_button.clicked.connect(accept_all_features)
    if embedded:
        feature_groups = (
            (open_group_one_center, 'المجموعة الأولى · الأساسيات'),
            (open_group_two_center, 'المجموعة الثانية · الذكاء المتقدم'),
            (open_group_three_center, 'المجموعة الثالثة · التوسع والتعلم'),
            (open_group_four_center, 'المجموعة الرابعة · إضافات JARVIS'),
            (open_group_five_center, 'المجموعة الخامسة · المرونة والقياس'),
            (open_group_six_center, 'المجموعة السادسة · الحوكمة والتعلم'),
            (open_group_seven_center, 'المجموعة السابعة · الاستمرارية والتحقق'),
            (open_group_eight_center, 'المجموعة الثامنة · البيئة والاستقلال'),
            (open_group_nine_center, 'المجموعة التاسعة · الأنوية المحلية'),
            (open_group_ten_center, 'المجموعة العاشرة · المختبرات والخطط'),
            (open_extra_center, 'القدرات الإضافية · عقل لونا الموصول'),
            (open_group_eleven_center, 'المجموعة الحادية عشرة · الأجهزة والإدراك'),
            (open_group_twelve_center, 'المجموعة الثانية عشرة · الملفات والوقت والتشخيص'),
            (open_group_thirteen_center, 'المجموعة الثالثة عشرة · الأرشيف والحقوق والأدلة'),
        )
        loaded_feature_groups = set()
        for _builder, _title in feature_groups:
            placeholder = QWidget(dialog)
            placeholder_layout = QVBoxLayout(placeholder)
            placeholder_layout.addWidget(QLabel('تُجهّز أدوات المجموعة عند فتح هذا التبويب أول مرة.'))
            feature_sections.addTab(placeholder, _title)

        def load_feature_group_page(tab_index):
            group_index = int(tab_index) - 1
            if group_index < 0 or group_index >= len(feature_groups) or group_index in loaded_feature_groups:
                return
            build_group_page, title = feature_groups[group_index]
            try:
                group_page = build_group_page(embedded=True)
                if group_page is None:
                    raise RuntimeError('تعذر إنشاء صفحة المجموعة.')
            except Exception as error:
                group_page = QWidget(dialog)
                group_layout = QVBoxLayout(group_page)
                group_layout.addWidget(QLabel('تعذر تجهيز المجموعة: ' + type(error).__name__))
            loaded_feature_groups.add(group_index)
            placeholder = feature_sections.widget(tab_index)
            feature_sections.removeTab(tab_index)
            if placeholder is not None:
                placeholder.deleteLater()
            feature_sections.insertTab(tab_index, group_page, title)
            feature_sections.setCurrentIndex(tab_index)

        feature_sections.currentChanged.connect(load_feature_group_page)
    else:
        close_button = QPushButton('إغلاق'); close_button.clicked.connect(dialog.accept)
        outer.addWidget(close_button)
        dialog.exec()
    return dialog


def open_group_four_center(embedded=False):
    if not GROUP_FOUR.data.get('groups', {}).get('group4', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة الرابعة من مركز المهارات أولًا.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة الرابعة: إضافات JARVIS — 8 ميزات')
    dialog.resize(900,720); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('إضافات JARVIS المحلية. لكل ميزة مفتاح مستقل. الأتمتة لا تعمل في الخلفية ولا تنفذ إجراءات حساسة دون مراجعة صريحة.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة الرابعة'); master.setChecked(all(x['enabled'] for x in GROUP_FOUR.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        c=QCheckBox('تفعيل هذه الميزة'); c.setChecked(GROUP_FOUR.enabled(key)); c.toggled.connect(lambda value,k=key:GROUP_FOUR.set_enabled(k,value)); checks[key]=c; lay.addWidget(c)
        out=QTextBrowser(); out.setMinimumHeight(170); lay.addWidget(out); return lay,out
    def run(out,fn):
        try: out.setPlainText(json.dumps(fn(),ensure_ascii=False,indent=2,default=str))
        except Exception as e: QMessageBox.warning(dialog,'تعذر تنفيذ الميزة',str(e))
    lay,out=page(36,'مركز القيادة الموحد','unified_command_center'); b=QPushButton('عرض حالة LOKY والمجموعات'); b.clicked.connect(lambda:run(out,GROUP_FOUR.command_center_status)); lay.addWidget(b)
    lay,out=page(37,'الإدراك السياقي المترابط','connected_context_awareness'); q=QLineEdit(); q.setPlaceholderText('موضوع أو سياق اختياري'); lay.addWidget(q); b=QPushButton('جمع مصادر السياق المحلية'); b.clicked.connect(lambda:run(out,lambda:GROUP_FOUR.context_snapshot(q.text()))); lay.addWidget(b)
    lay,out=page(38,'محرك الأتمتة القائم على الأحداث','event_driven_automation'); name=QLineEdit(); name.setPlaceholderText('اسم القاعدة'); event=QLineEdit(); event.setPlaceholderText('الحدث'); action=QLineEdit(); action.setPlaceholderText('الإجراء المقترح'); lay.addWidget(name); lay.addWidget(event); lay.addWidget(action)
    row=QHBoxLayout(); b=QPushButton('حفظ قاعدة (متوقفة افتراضيًا)'); b.clicked.connect(lambda:run(out,lambda:GROUP_FOUR.add_event_rule(name.text(),event.text(),action.text(),False))); row.addWidget(b); r=QPushButton('عرض القواعد'); r.clicked.connect(lambda:run(out,GROUP_FOUR.event_rules)); row.addWidget(r); lay.addLayout(row)
    lay,out=page(39,'استمرارية المهام واستعادتها','task_continuity_recovery'); title=QLineEdit(); title.setPlaceholderText('عنوان المهمة'); state=QComboBox(); state.addItems(['قيد التخطيط','قيد التنفيذ','مكتملة','متوقفة']); notes=QLineEdit(); notes.setPlaceholderText('ملاحظات أو آخر نقطة وصلت إليها'); lay.addWidget(title); lay.addWidget(state); lay.addWidget(notes)
    row=QHBoxLayout(); b=QPushButton('حفظ نقطة استعادة'); b.clicked.connect(lambda:run(out,lambda:GROUP_FOUR.save_task_checkpoint(title.text(),state.currentText(),notes.text()))); row.addWidget(b); r=QPushButton('عرض نقاط الاستعادة'); r.clicked.connect(lambda:run(out,GROUP_FOUR.task_recovery_snapshot)); row.addWidget(r); lay.addLayout(row)
    lay,out=page(40,'التشخيص السببي للأعطال','causal_failure_diagnostics'); err=QTextEdit(); err.setPlaceholderText('الصق رسالة الخطأ أو اشرح العطل'); err.setMaximumHeight(120); lay.addWidget(err); b=QPushButton('تحليل الأسباب المحتملة'); b.clicked.connect(lambda:run(out,lambda:GROUP_FOUR.diagnose(err.toPlainText()))); lay.addWidget(b)
    lay,out=page(41,'طبقة التحكم الموحدة بالتطبيقات','unified_app_control'); b=QPushButton('عرض التطبيقات والعمليات الحالية (قراءة فقط)'); b.clicked.connect(lambda:run(out,GROUP_FOUR.app_control_status)); lay.addWidget(b)
    lay,out=page(42,'HUD عائمة على سطح المكتب','desktop_floating_hud'); b=QPushButton('فحص حالة ومتطلبات HUD'); b.clicked.connect(lambda:run(out,GROUP_FOUR.hud_status)); lay.addWidget(b)
    lay,out=page(43,'إدارة أولويات وموارد المهام','realtime_task_priorities'); b=QPushButton('فحص موارد الجهاز والعمليات'); b.clicked.connect(lambda:run(out,GROUP_FOUR.resource_priorities)); lay.addWidget(b)
    def toggle_all(value):
        for _,_,key in GROUP_FOUR_FEATURES: GROUP_FOUR.set_enabled(key,value)
        for c in checks.values(): c.blockSignals(True); c.setChecked(value); c.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog


def open_group_five_center(embedded=False):
    if not GROUP_FIVE.data.get('groups', {}).get('group5', True) and not embedded:
        QMessageBox.information(window, 'المجموعة متوقفة', 'فعّل المجموعة الخامسة من مركز المهارات أولًا.'); return None
    dialog=QWidget(window) if embedded else QDialog(window)
    dialog.setWindowTitle('المجموعة الخامسة: المرونة والقياس \u2014 8 ميزات')
    dialog.resize(900,720); dialog.setLayoutDirection(Qt.RightToLeft); root=QVBoxLayout(dialog)
    intro=QLabel('خدمات مرونة وقياس محلية: التنبؤ بالمخاطر، الوعي بالنشاط، الإيماءات، الأرشيف الذكي، مجلس الخبراء، التوأم الرقمي، البحث الطبيعي، وحارس جودة الكود. كل شيء داخل مجلد المشروع وبدون تنفيذ تلقائي.')
    intro.setWordWrap(True); root.addWidget(intro)
    master=QCheckBox('تشغيل كل ميزات المجموعة الخامسة'); master.setChecked(all(x['enabled'] for x in GROUP_FIVE.rows())); root.addWidget(master)
    tabs=QTabWidget(); root.addWidget(tabs,1); checks={}
    def page(number,title,key):
        w=QWidget(); lay=QVBoxLayout(w); tabs.addTab(w,f'{number}. {title}')
        c=QCheckBox('تفعيل هذه الميزة'); c.setChecked(GROUP_FIVE.enabled(key)); c.toggled.connect(lambda value,k=key:GROUP_FIVE.set_enabled(k,value)); checks[key]=c; lay.addWidget(c)
        out=QTextBrowser(); out.setMinimumHeight(170); lay.addWidget(out); return lay,out
    def run(out,fn):
        try: out.setPlainText(json.dumps(fn(),ensure_ascii=False,indent=2,default=str))
        except Exception as e: QMessageBox.warning(dialog,'تعذر تنفيذ الميزة',str(e))
    lay,out=page(44,'التنبؤ بالمشكلات والمخاطر','risk_problem_forecast'); err=QTextEdit(); err.setPlaceholderText('الصق آخر سجل أخطاء للتحليل'); err.setMaximumHeight(110); lay.addWidget(err)
    b=QPushButton('حلّل المخاطر المحتملة'); b.clicked.connect(lambda:run(out,lambda:GROUP_FIVE.forecast_risks(err.toPlainText()))); lay.addWidget(b)
    lay,out=page(45,'الوعي بتغير النشاط','activity_change_awareness'); b=QPushButton('شرح: هذه الميزة تعمل تلقائيًا من عينات النشاط'); b.clicked.connect(lambda:run(out,GROUP_FIVE.rows)); lay.addWidget(b)
    lay,out=page(46,'التحكم بإيماءات اليد','hand_gesture_control'); b=QPushButton('عرض الإيماءات المسجلة'); b.clicked.connect(lambda:run(out,GROUP_FIVE.list_gestures)); lay.addWidget(b)
    lay,out=page(47,'الأرشيف الذكي','smart_archive'); b=QPushButton('عرض اللقطات المحفوظة'); b.clicked.connect(lambda:run(out,GROUP_FIVE.list_snapshots)); lay.addWidget(b)
    lay,out=page(48,'مجلس الخبراء','expert_council'); b=QPushButton('عرض أعضاء المجلس'); b.clicked.connect(lambda:run(out,GROUP_FIVE.list_experts)); lay.addWidget(b)
    lay,out=page(49,'التوأم الرقمي للكمبيوتر','computer_digital_twin'); b=QPushButton('التقط لقطة توأم للمشروع'); b.clicked.connect(lambda:run(out,lambda:GROUP_FIVE.snapshot_twin())); lay.addWidget(b)
    lay,out=page(50,'البحث الطبيعي عن الملفات','natural_file_search'); q=QLineEdit(); q.setPlaceholderText('ابحث بالعربي: مثال: محاضرة pdf'); lay.addWidget(q); b=QPushButton('ابحث في ملفات المشروع'); b.clicked.connect(lambda:run(out,lambda:GROUP_FIVE.natural_file_search(q.text()))); lay.addWidget(b)
    lay,out=page(51,'حارس جودة الكود','code_quality_guard'); b=QPushButton('افحص جودة ملفات المشروع'); b.clicked.connect(lambda:run(out,lambda:GROUP_FIVE.code_quality_report([BASE_DIR/'main.py']))); lay.addWidget(b)
    def toggle_all(value):
        for _,_,key in GROUP_FIVE_FEATURES: GROUP_FIVE.set_enabled(key,value)
        for c in checks.values(): c.blockSignals(True); c.setChecked(value); c.blockSignals(False)
    master.toggled.connect(toggle_all)
    if not embedded:
        close=QPushButton('إغلاق'); close.clicked.connect(dialog.accept); root.addWidget(close)
        dialog.exec()
    return dialog