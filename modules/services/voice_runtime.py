# -*- coding: utf-8 -*-
"""تشغيل الصوت والاستماع — منتقاة حرفيًا من main.py (المرحلة 4، دفعة D1: State Owner).

هذه الوحدة هي **المالك الوحيد** لحالة التشغيل الصوتي بعد هذه الدفعة:
VOICE_RATE وcurrent_audio_file وcurrent_viseme_timeline وcurrent_speech_prosody_timeline
وcurrent_tts_text وinterrupt_monitor وwake_word_worker وvoice_worker
وcontinuous_voice_worker وFORCE_VOICE_ONCE.

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل أسماء REQUIRED لا غير
(فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض الناقص والزائد. كل الأسماء المربوطة
تُقرأ وقت تنفيذ الدوال لا وقت التثبيت، والربط في main قبل `app.exec()`.

`tts_workers` يبقى قائمة main المشتركة بالمرجع (تُلحق/تُنزع عناصر فقط، لا تُعاد
إسنادها أبدًا) — نفس نمط cleanup_audio_files في ui/page_actions.

تعديلان موثقان على الأجسام المنقولة (الوحيدان، لأسباب معمارية):
1. الحذف المؤقت لملفات الصوت أصبح عبر `_remove_temp_audio` المربوطة من main —
   حارس المعمارية (tests/test_architecture_guards.py) يمنع primitives حساسة جديدة
   خارج البوابة، وقائمة استثناء البوابة مجمدة لا تُضاف إليها أسماء؛ الحذف نفسه
   في main (نطاق main الحالي) بنفس السلوك حرفيًا.
2. `WakeWordWorker` يُربط من main بدل استيراد مباشر (lok_wake_word يستورد numpy
   عند الاستيراد — يبقى استيراد إقلاع main كما هو).

مستعرضات الحالة من main تستخدم المفاتيح الصريحة: get_voice_rate/set_voice_rate
(تحفظ في PARTIAL_FEATURES مثل مواقع main السابقة) وvoice_worker_active
وcancel_voice_worker وcontinuous_voice_active وcontinuous_voice_worker_ref.
"""
from __future__ import annotations

import os

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtMultimedia import QMediaPlayer

from modules.workers.background import (
    ContinuousVoiceWorker,
    SpeechInterruptMonitor,
    TTSWorker,
    VoiceWorker,
)
from loky_speech import clean_for_speech, strip_wake_prefix
from luna_voice_profiles import voicetut_checkpoint_status
from luna_avatar_behavior import (
    build_approximate_viseme_timeline,
    build_approximate_speech_prosody_timeline,
    speech_prosody_at,
)

REQUIRED = (
    'WakeWordWorker',
    '_remove_temp_audio',
    'CAPABILITIES',
    'LOK',
    'PARTIAL_FEATURES',
    '_repolish',
    'add_chat_message',
    'continuous_button',
    'continuous_voice_action',
    'ev_avatar',
    'ev_state',
    'message_input',
    'mic_button',
    'player',
    'send_message',
    'settings_audio_status',
    'sync_home_wake_state',
    'tts_workers',
    'voice_reply_checkbox',
    'voice_selector',
    'wake_word_action',
)
_bound: dict = {}

# حالة التشغيل الصوتي — ملكية هذه الوحدة من دفعة D1 (لا يقرؤها main مباشرة بعد الآن).
VOICE_RATE = '-5%'
current_audio_file = None
current_viseme_timeline = []
current_speech_prosody_timeline = []
current_tts_text = ''
interrupt_monitor = None
wake_word_worker = None
voice_worker = None
continuous_voice_worker = None
FORCE_VOICE_ONCE = False  # يضبطه زر «استماع» ليُشغَّل ردّ واحد حتى لو «الرد بالصوت» مغلق


def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'voice_runtime bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def get_voice_rate():
    """سرعة الكلام الحالية (قراءة آمنة من main بعد نقل الملكية)."""
    return VOICE_RATE


def set_voice_rate(value):
    """ضبط سرعة الكلام وحفظها في PARTIAL_FEATURES — نفس سلوك مواقع main السابقة."""
    global VOICE_RATE
    VOICE_RATE = str(value)
    PARTIAL_FEATURES.state['voice_rate'] = VOICE_RATE
    PARTIAL_FEATURES._save()


def cancel_voice_worker(wait_ms: int = 0) -> None:
    """إلغاء عامل التسجيل الأحادي — نفس سلوك sites main السابقة (انتظار اختياري)."""
    global voice_worker
    if voice_worker is not None and voice_worker.isRunning():
        voice_worker.cancel()
        if wait_ms:
            voice_worker.wait(wait_ms)


def continuous_voice_active() -> bool:
    """هل الاستماع المستمر يعمل الآن؟"""
    return continuous_voice_worker is not None and continuous_voice_worker.isRunning()


def continuous_voice_worker_ref():
    """المرجع الحالي لعامل الاستماع المستمر (قد يكون None) — للوحات القراءة فقط."""
    return continuous_voice_worker


def play_audio(filename, viseme_timeline=None, spoken_text='', prosody_timeline=None):
    global current_audio_file, FORCE_VOICE_ONCE
    global current_viseme_timeline, current_speech_prosody_timeline, current_tts_text
    voice_off = (not voice_reply_checkbox.isChecked()) and not FORCE_VOICE_ONCE
    FORCE_VOICE_ONCE = False
    if LOK.emergency_stopped or voice_off:
        current_viseme_timeline = []
        current_speech_prosody_timeline = []
        current_tts_text = ''
        ev_avatar.set_viseme(None, 0.0)
        ev_avatar.set_speech_prosody()
        resume_continuous_voice()
        try: _remove_temp_audio(filename)
        except OSError: pass
        QTimer.singleShot(300, start_wake_word_listener)
        return
    try:
        player.stop()
        current_viseme_timeline = list(viseme_timeline or [])
        current_speech_prosody_timeline = list(prosody_timeline or [])
        current_tts_text = str(spoken_text or '')
        ev_avatar.set_speech_prosody()
        player.setSource(QUrl.fromLocalFile(os.path.abspath(filename)))
        current_audio_file = filename
        ev_avatar.set_state('speaking')
        player.play()
        if 'settings_audio_status' in globals():
            settings_audio_status.setText('صوت LUNA يعمل الآن؛ حركة الفم تتبع التوقيت المتاح من محرك الصوت.')
        start_speech_interrupt_monitor()
    except Exception as error:
        current_viseme_timeline = []
        current_speech_prosody_timeline = []
        current_tts_text = ''
        ev_avatar.set_viseme(None, 0.0)
        ev_avatar.set_speech_prosody()
        if ev_avatar.state == 'speaking':
            ev_avatar.set_state('ready')
        add_chat_message('الصوت', 'تعذر تشغيل الصوت: ' + str(error), '#ff7777')
        if 'settings_audio_status' in globals():
            settings_audio_status.setText('تعذر تشغيل معاينة الصوت: ' + type(error).__name__)
        resume_continuous_voice()
        QTimer.singleShot(300, start_wake_word_listener)


def _on_audio_duration_changed(duration_ms):
    global current_viseme_timeline, current_speech_prosody_timeline
    if not current_viseme_timeline and current_tts_text and duration_ms > 0:
        current_viseme_timeline = build_approximate_viseme_timeline(current_tts_text, duration_ms)
    if not current_speech_prosody_timeline and current_tts_text and duration_ms > 0:
        current_speech_prosody_timeline = build_approximate_speech_prosody_timeline(
            current_tts_text, duration_ms
        )


def _update_luna_speech_prosody(position_ms):
    if ev_avatar.state != 'speaking':
        ev_avatar.set_speech_prosody()
        return
    pace, energy, emphasis, pause = speech_prosody_at(
        position_ms, current_speech_prosody_timeline
    )
    ev_avatar.set_speech_prosody(pace, energy, emphasis, pause)


def _update_luna_lipsync(position_ms):
    _update_luna_speech_prosody(position_ms)
    if ev_avatar.state != 'speaking':
        return
    position = float(position_ms)
    for event in current_viseme_timeline:
        start_ms = float(event.get('start_ms', 0.0))
        end_ms = float(event.get('end_ms', 0.0))
        if start_ms <= position < end_ms:
            progress = max(0.0, min(1.0, (position - start_ms) / max(1.0, end_ms - start_ms)))
            edge = min(1.0, progress / 0.18, (1.0 - progress) / 0.18)
            weight = max(0.0, min(1.0, 0.78 * edge))
            ev_avatar.set_viseme(event.get('viseme'), weight)
            return
    ev_avatar.set_viseme(None, 0.0)


def on_audio_status_changed(status):
    global current_viseme_timeline, current_speech_prosody_timeline, current_tts_text
    if status in (QMediaPlayer.MediaStatus.EndOfMedia, QMediaPlayer.MediaStatus.InvalidMedia):
        current_viseme_timeline = []
        current_speech_prosody_timeline = []
        current_tts_text = ''
        ev_avatar.set_viseme(None, 0.0)
        ev_avatar.set_speech_prosody()
        if ev_avatar.state == 'speaking':
            ev_avatar.set_state('ready')
        stop_speech_interrupt_monitor()
        resume_continuous_voice()
        QTimer.singleShot(300, start_wake_word_listener)


def _apply_async_tts_viseme_alignment(worker, timeline):
    """Use late character-aligned visemes only while this worker's audio is playing."""
    global current_viseme_timeline
    try:
        if (not timeline or not current_audio_file or not worker.output_path
                or ev_avatar.state != 'speaking' or LOK.emergency_stopped):
            return
        current_path = os.path.normcase(os.path.abspath(current_audio_file))
        worker_path = os.path.normcase(os.path.abspath(worker.output_path))
        if current_path == worker_path:
            current_viseme_timeline = list(timeline)
    except Exception as error:
        LOK.audit('arabic_tts_alignment_apply_error', {'error': type(error).__name__})


def speak_text(text, force=False):
    global FORCE_VOICE_ONCE
    # force=True: زر «استماع» تحت الرد؛ يتجاوز خيار «الرد بالصوت» فقط، ويحترم الطوارئ والخصوصية وصلاحية الصوت.
    voice_off = (not force) and (not voice_reply_checkbox.isChecked())
    if LOK.emergency_stopped or voice_off or not CAPABILITIES.enabled('voice_output'):
        resume_continuous_voice()
        QTimer.singleShot(300, start_wake_word_listener)
        return
    pack_status = voicetut_checkpoint_status()
    if not pack_status['ready']:
        if force and 'settings_audio_status' in globals():
            settings_audio_status.setText(pack_status['reason'])
        resume_continuous_voice()
        QTimer.singleShot(300, start_wake_word_listener)
        return
    spoken = clean_for_speech(text)  # من غير ماركداون/كود/لينكات/إيموجي، ومقصوص عند نهاية جملة
    if not spoken:
        resume_continuous_voice()
        QTimer.singleShot(300, start_wake_word_listener)
        return
    text = spoken
    if force:
        FORCE_VOICE_ONCE = True
    # لا تشارك الميكروفون بين مستمع كلمة التنشيط ومراقب مقاطعة الصوت.
    if wake_word_worker is not None and wake_word_worker.isRunning():
        stop_wake_word_listener()
    # لا تكدّس أصواتًا قديمة؛ الرد الجديد يلغي الرد السابق.
    try: player.stop()
    except Exception: pass
    for old_worker in list(tts_workers):
        old_worker.cancel()
    tts = TTSWorker(text, voice_selector.currentData(), VOICE_RATE)
    tts_workers.append(tts)
    tts.file_ready.connect(
        lambda path, t=tts: play_audio(path, t.viseme_timeline, t.text, t.prosody_timeline)
    )
    tts.viseme_ready.connect(lambda timeline, t=tts: _apply_async_tts_viseme_alignment(t, timeline))
    tts.error_ready.connect(lambda e: (add_chat_message('الصوت', 'تعذر إنشاء الصوت: ' + e, '#ff7777'), resume_continuous_voice(), QTimer.singleShot(300, start_wake_word_listener)))
    tts.finished.connect(lambda t=tts: tts_workers.remove(t) if t in tts_workers else None)
    tts.start()


def stop_speech_interrupt_monitor():
    global interrupt_monitor
    monitor = interrupt_monitor
    interrupt_monitor = None
    if monitor is not None and monitor.isRunning():
        monitor.cancel()
        if not monitor.wait(1200):
            # The short-lived input stream normally closes immediately.
            monitor.requestInterruption()


def on_speech_interrupt():
    if player.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
        return
    stop_audio()
    add_chat_message('الصوت', 'سمعتك بتتكلم؛ أوقفت ردي. كمل كلامك.', '#7ee7cf')
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        resume_continuous_voice()
    else:
        QTimer.singleShot(180, start_voice)


def start_speech_interrupt_monitor():
    global interrupt_monitor
    if not CAPABILITIES.enabled('voice_interruption'):
        return
    if LOK.emergency_stopped or PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
        return
    stop_speech_interrupt_monitor()
    monitor = SpeechInterruptMonitor()
    interrupt_monitor = monitor
    monitor.speech_detected.connect(on_speech_interrupt)
    monitor.error_ready.connect(lambda error: ev_state.setToolTip('تعذر رصد المقاطعة الصوتية: ' + error))
    monitor.start()


def stop_audio():
    global current_audio_file, current_viseme_timeline, current_speech_prosody_timeline, current_tts_text
    current_viseme_timeline = []
    current_speech_prosody_timeline = []
    current_tts_text = ''
    ev_avatar.set_viseme(None, 0.0)
    ev_avatar.set_speech_prosody()
    if ev_avatar.state == 'speaking':
        ev_avatar.set_state('ready')
    stop_speech_interrupt_monitor()
    try:
        player.stop()
        player.setSource(QUrl())
    except Exception:
        pass
    for tts in list(tts_workers):
        try: tts.cancel()
        except Exception: pass
    if current_audio_file:
        try: _remove_temp_audio(current_audio_file)
        except OSError: pass
        current_audio_file = None


def sync_wake_word_action(enabled):
    previous = wake_word_action.blockSignals(True)
    wake_word_action.setChecked(bool(enabled))
    wake_word_action.blockSignals(previous)
    # The dashboard mirrors the same real wake-word state.
    if 'sync_home_wake_state' in globals():
        sync_home_wake_state(enabled)


def stop_wake_word_listener():
    global wake_word_worker
    current = wake_word_worker
    if current is None:
        return
    if current.isRunning():
        current.cancel()
        if not current.wait(4000):
            add_chat_message('الصوت', 'طلبت إيقاف مستمع كلمة التنشيط، لكنه لم يغلق بعد. لن أشغّل مستمعًا آخر قبل انتهائه.', '#ffcc66')
            return
    wake_word_worker = None


def wake_word_error(error):
    add_chat_message('كلمة التنشيط', 'تعذر تشغيل الاستماع لكلمة «LUNA»: ' + str(error), '#ff7777')
    stop_wake_word_listener()
    PARTIAL_FEATURES.state['wake_word_enabled'] = False
    PARTIAL_FEATURES._save()
    sync_wake_word_action(False)


def wake_word_detected():
    stop_wake_word_listener()
    if LOK.emergency_stopped or PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
        return
    add_chat_message('الصوت', 'سمعت كلمة «لوك». اتفضل، أنا سامعك.', '#7ee7cf')
    QTimer.singleShot(180, start_voice)


def start_wake_word_listener():
    global wake_word_worker
    if not PARTIAL_FEATURES.state.get('wake_word_enabled', False):
        return
    if LOK.emergency_stopped or PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
        return
    if not CAPABILITIES.enabled('wake_word_listener') or not CAPABILITIES.enabled('voice_input'):
        return
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        return
    if voice_worker is not None and voice_worker.isRunning():
        return
    if wake_word_worker is not None and wake_word_worker.isRunning():
        return
    wake_word_worker = WakeWordWorker('لونا')
    wake_word_worker.activated.connect(wake_word_detected)
    wake_word_worker.error_ready.connect(wake_word_error)
    wake_word_worker.status_ready.connect(ev_state.setText)
    wake_word_worker.start()


def toggle_wake_word(enabled):
    PARTIAL_FEATURES.state['wake_word_enabled'] = bool(enabled)
    PARTIAL_FEATURES._save()
    if enabled:
        if LOK.emergency_stopped or PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
            PARTIAL_FEATURES.state['wake_word_enabled'] = False
            PARTIAL_FEATURES._save()
            sync_wake_word_action(False)
            add_chat_message('الخصوصية', 'لا يمكن تشغيل كلمة التنشيط أثناء إيقاف الطوارئ أو وضع الخصوصية الخاص.', '#ffcc66')
            return
        if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
            PARTIAL_FEATURES.state['wake_word_enabled'] = False
            PARTIAL_FEATURES._save()
            sync_wake_word_action(False)
            add_chat_message('الصوت', 'أوقف الاستماع المستمر أولًا؛ لا يمكن تشغيل مستمعين للميكروفون معًا.', '#ffcc66')
            return
        add_chat_message('الصوت', 'كلمة التنشيط مفعّلة. قل «LUNA» أو «لونا» لبدء تسجيل أمرك؛ التحليل محلي ولا يُحفظ الصوت.', '#7ee7cf')
        start_wake_word_listener()
    else:
        stop_wake_word_listener()
        add_chat_message('الصوت', 'تم إيقاف كلمة التنشيط والميكروفون في وضع الانتظار.', '#8fb7c8')


def resume_continuous_voice():
    if (continuous_voice_worker is not None and continuous_voice_worker.isRunning()
            and not LOK.emergency_stopped
            and PARTIAL_FEATURES.state.get('privacy_mode') != 'private'):
        continuous_voice_worker.resume()


def sync_continuous_voice_action(checked):
    previous = continuous_voice_action.blockSignals(True)
    continuous_voice_action.setChecked(bool(checked))
    continuous_voice_action.blockSignals(previous)


def stop_continuous_voice(show_message=False):
    global continuous_voice_worker
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        continuous_voice_worker.cancel()
        if not continuous_voice_worker.wait(5000):
            add_chat_message('الصوت', 'طلبت إيقاف الميكروفون، لكنه لم يغلق بعد. حاول الإيقاف مرة أخرى.', '#ff7777')
            return
    continuous_voice_worker = None
    continuous_button.setText('∞')
    continuous_button.setChecked(False) if hasattr(continuous_button, 'setChecked') else None
    continuous_button.setProperty('active', False); _repolish(continuous_button)
    sync_continuous_voice_action(False)
    mic_button.setEnabled(True)
    if show_message:
        add_chat_message('الصوت', 'تم إيقاف الاستماع المستمر.', '#8fb7c8')


def start_continuous_voice():
    global continuous_voice_worker
    if wake_word_worker is not None and wake_word_worker.isRunning():
        stop_wake_word_listener()
    if LOK.emergency_stopped:
        add_chat_message('نظام الأمان', 'إيقاف الطوارئ مفعّل؛ لا يمكن تشغيل الميكروفون.', '#ff7777')
        sync_continuous_voice_action(False)
        return
    if PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
        add_chat_message('الخصوصية', 'وضع الخصوصية الخاص يمنع تشغيل الاستماع المستمر.', '#ffcc66')
        sync_continuous_voice_action(False)
        return
    if not CAPABILITIES.enabled('continuous_voice') or not CAPABILITIES.enabled('voice_input'):
        add_chat_message('الصوت', 'فعّل مهارتي الاستماع المستمر والإدخال الصوتي من مركز المهارات أولًا.', '#ffcc66')
        sync_continuous_voice_action(False)
        return
    if voice_worker is not None and voice_worker.isRunning():
        add_chat_message('الصوت', 'انتظر انتهاء التسجيل الصوتي الحالي ثم شغّل الاستماع المستمر.', '#ffcc66')
        sync_continuous_voice_action(False)
        return
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        return
    continuous_voice_worker = ContinuousVoiceWorker()
    continuous_voice_worker.text_ready.connect(voice_to_text)
    continuous_voice_worker.error_ready.connect(continuous_voice_error)
    continuous_voice_worker.status_ready.connect(ev_state.setText)
    continuous_voice_worker.finished.connect(continuous_voice_finished)
    continuous_button.setText('■')
    continuous_button.setProperty('active', True); _repolish(continuous_button)
    sync_continuous_voice_action(True)
    mic_button.setEnabled(False)
    ev_avatar.set_state('listening')
    continuous_voice_worker.start()
    add_chat_message('الصوت', 'الاستماع المستمر يعمل الآن. الميكروفون نشط ما دامت الميزة مفعّلة؛ اضغط ■ لإيقافه.', '#7ee7cf')


def continuous_voice_error(error):
    add_chat_message('خطأ الميكروفون', str(error), '#ff7777')
    stop_continuous_voice()


def continuous_voice_finished():
    global continuous_voice_worker
    continuous_voice_worker = None
    continuous_button.setText('∞')
    continuous_button.setProperty('active', False); _repolish(continuous_button)
    sync_continuous_voice_action(False)
    mic_button.setEnabled(True)
    if not LOK.emergency_stopped:
        ev_avatar.set_state('ready')
        ev_state.setText('SYSTEM ONLINE  •  READY TO ASSIST')
    QTimer.singleShot(350, start_wake_word_listener)


def toggle_continuous_voice():
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        stop_continuous_voice(show_message=True)
    else:
        start_continuous_voice()


def voice_to_text(text):
    if continuous_voice_worker is not None and continuous_voice_worker.isRunning():
        continuous_voice_worker.pause()
        # Safety watchdog: never leave the listener paused indefinitely on an early-return command.
        QTimer.singleShot(45000, resume_continuous_voice)
    ev_avatar.set_state('thinking')
    message_input.setPlainText(strip_wake_prefix(text))  # «لوكي افتح كروم» → «افتح كروم»
    send_message()


def voice_error(error):
    resume_continuous_voice()
    QTimer.singleShot(350, start_wake_word_listener)
    ev_avatar.set_state('error')
    ev_state.setText('VOICE INPUT ERROR')
    add_chat_message('الصوت', str(error), '#ff7777')
    mic_button.setEnabled(True); mic_button.setText('🎙')
    QTimer.singleShot(2200, lambda: (ev_avatar.set_state('ready'), ev_state.setText('SYSTEM ONLINE  •  READY TO ASSIST')))


def start_voice():
    global voice_worker
    if wake_word_worker is not None and wake_word_worker.isRunning():
        stop_wake_word_listener()
    if LOK.emergency_stopped:
        add_chat_message('نظام الأمان', 'إيقاف الطوارئ مفعّل؛ تم تعطيل تسجيل الصوت.', '#ff7777')
        return
    if not CAPABILITIES.enabled('voice_input'):
        add_chat_message('الصوت', 'ميزة الإدخال الصوتي معطّلة من مركز المهارات.', '#ff7777')
        return
    if not mic_button.isEnabled(): return
    mic_button.setEnabled(False); mic_button.setText('...')
    ev_avatar.set_state('listening')
    ev_state.setText('LISTENING  •  SPEAK NOW')
    voice_worker = VoiceWorker()
    voice_worker.text_ready.connect(voice_to_text)
    voice_worker.error_ready.connect(voice_error)
    voice_worker.finished.connect(lambda: (mic_button.setEnabled(True), mic_button.setText('🎙'), ev_state.setText('SYSTEM ONLINE  •  READY TO ASSIST') if ev_avatar.state == 'listening' else None, ev_avatar.set_state('ready') if ev_avatar.state == 'listening' else None))
    voice_worker.start()
