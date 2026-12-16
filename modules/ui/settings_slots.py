# -*- coding: utf-8 -*-
"""مواضع إعدادات الواجهة (Slots) — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 25).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
37 اسمًا لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

from modules.ui.i18n import active_language, translate_block

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QFileDialog
)
from loky_persona import (
    DEFAULT as PERSONA_DEFAULT,
)
from luna_avatar_performance import resolve_profile
from luna_voice_profiles import (
    DEFAULT_VOICE, voicetut_checkpoint_status,
)
from pathlib import Path
import os, psutil

from modules.core.features.veio_model_capabilities import (
    EVIDENCE_ADAPTER,
    capabilities_for,
)
from modules.core.providers.model_capabilities import probe_deepseek_account
from modules.foundation.secrets import scrub_text

REQUIRED = (
    'CAPABILITIES',
    'FONT_SCALE_STEPS',
    'LOK',
    'PARTIAL_FEATURES',
    '_persona_sliders',
    '_sync_voice_page_status',
    '_theme_mode_actions',
    'agent_monitor_combo',
    'apply_font_scale',
    'apply_luna_theme',
    'ev_avatar',
    'message_input',
    'persona_save_timer',
    'privacy_normal_action',
    'privacy_private_action',
    'refresh_system_prompt',
    'select_chat_provider',
    'send_message',
    'settings_accent_combo',
    'settings_audio_status',
    'settings_avatar_performance_combo',
    'settings_feedback',
    'settings_persona_status',
    'settings_privacy_combo',
    'settings_provider_combo',
    'settings_deepseek_probe_button',
    'settings_deepseek_probe_status',
    'settings_theme_combo',
    'speak_text',
    'stop_audio',
    'sync_dashboard_privacy',
    'sync_settings_provider_status',
    'voice_pack_status_label',
    'voice_reply_checkbox',
    'voice_selector',
    'wake_word_action',
    'window',
)
_bound: dict = {}


def _tr(value):
    return translate_block(value, active_language())

CAPABILITIES = None
FONT_SCALE_STEPS = None
LOK = None
PARTIAL_FEATURES = None
_persona_sliders = None
_sync_voice_page_status = None
_theme_mode_actions = None
agent_monitor_combo = None
apply_font_scale = None
apply_luna_theme = None
ev_avatar = None
message_input = None
persona_save_timer = None
privacy_normal_action = None
privacy_private_action = None
refresh_system_prompt = None
select_chat_provider = None
send_message = None
settings_accent_combo = None
settings_audio_status = None
settings_avatar_performance_combo = None
settings_feedback = None
settings_persona_status = None
settings_privacy_combo = None
settings_provider_combo = None
settings_deepseek_probe_button = None
settings_deepseek_probe_status = None
settings_theme_combo = None
speak_text = None
stop_audio = None
sync_dashboard_privacy = None
sync_settings_provider_status = None
voice_pack_status_label = None
voice_reply_checkbox = None
voice_selector = None
wake_word_action = None
window = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'settings_slots bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)




class _DeepSeekProbeSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)


class _DeepSeekProbeWorker(QRunnable):
    """Run the DeepSeek account diagnostic without blocking the Qt UI thread."""

    def __init__(self):
        super().__init__()
        self.signals = _DeepSeekProbeSignals()

    def run(self):
        try:
            result = probe_deepseek_account(timeout=12.0)
        except Exception as exc:
            self.signals.failed.emit(str(scrub_text(str(exc)))[:240])
        else:
            self.signals.finished.emit(result)


class _DeepSeekProbeController(QObject):
    @Slot(object)
    def finished(self, result):
        _ACTIVE_DEEPSEEK_PROBE_WORKERS.clear()
        if settings_deepseek_probe_button is not None:
            settings_deepseek_probe_button.setEnabled(True)
        if settings_deepseek_probe_status is None:
            return

        models = result.get("models") or {}
        balance = result.get("balance") or {}
        lines = [
            "المفتاح صالح" if result.get("credential_valid") else "تعذر التحقق من المفتاح"
        ]
        if models.get("ok"):
            catalog = models.get("catalog") or []
            model_lines = []
            for row in catalog[:8]:
                label = (
                    f"{row.get('id')} ({row.get('name')})"
                    if row.get("name") else str(row.get("id"))
                )
                details = []
                context_tokens = row.get("context_window_tokens")
                output_tokens = row.get("max_output_tokens")
                if isinstance(context_tokens, int):
                    details.append(_tr(f"سياق {context_tokens:,}"))
                if isinstance(output_tokens, int):
                    details.append(_tr(f"إخراج {output_tokens:,}"))
                input_modalities = row.get("input_modalities")
                output_modalities = row.get("output_modalities")
                if input_modalities:
                    details.append(_tr("إدخال " + "/".join(map(str, input_modalities))))
                if output_modalities:
                    details.append(_tr("إخراج " + "/".join(map(str, output_modalities))))
                if row.get("supported_effort_levels"):
                    details.append(
                        "Thinking " + "/".join(map(str, row["supported_effort_levels"]))
                    )
                model_id = str(row.get("id", "")).strip()
                if model_id in {"deepseek-flash", "deepseek-v4-pro"}:
                    capability_record = capabilities_for("deepseek", model_id)
                    flags = capability_record.get("capabilities") or {}
                    labels = [
                        label for key, label in (
                            ("image_input", _tr("صور")),
                            ("native_tool_calls", _tr("أدوات")),
                            ("streaming", _tr("بث")),
                            ("structured_output", "JSON-object"),
                        )
                        if flags.get(key)
                    ]
                    if labels:
                        details.append("VEIO: " + "/".join(labels))
                    if capability_record.get("evidence") == EVIDENCE_ADAPTER:
                        details.append(_tr("محول VEIO منفّذ"))
                    elif capability_record.get("evidence"):
                        details.append(_tr("موثق من المزود؛ غير مختبر حيًا"))
                model_lines.append(
                    label + (f" — {'؛ '.join(details)}" if details else "")
                )
            lines.append(
                "النماذج المتاحة:\n" + (
                    "\n".join(model_lines) if model_lines else "لم تُرجع القائمة موديلات"
                )
            )
        else:
            lines.append("تعذر قراءة قائمة النماذج")
        if balance.get("ok"):
            state = "الرصيد كافٍ" if balance.get("is_available") else "الرصيد غير كافٍ"
            totals = [
                f"{row.get('currency')} {row.get('total_balance')}"
                for row in balance.get("balance_infos", [])[:4]
            ]
            lines.append(state + (": " + " / ".join(totals) if totals else ""))
        else:
            lines.append("حالة الرصيد غير متاحة")
        settings_deepseek_probe_status.setText(" · ".join(_tr(line) for line in lines))

    @Slot(str)
    def failed(self, error):
        _ACTIVE_DEEPSEEK_PROBE_WORKERS.clear()
        if settings_deepseek_probe_button is not None:
            settings_deepseek_probe_button.setEnabled(True)
        if settings_deepseek_probe_status is not None:
            settings_deepseek_probe_status.setText(_tr("فشل فحص DeepSeek: " + str(error)[:240]))


_ACTIVE_DEEPSEEK_PROBE_WORKERS = []
_DEEPSEEK_PROBE_CONTROLLER = _DeepSeekProbeController()


def settings_deepseek_probe_clicked():
    """Check DeepSeek model availability and balance without exposing the key."""
    if settings_deepseek_probe_button is None or settings_deepseek_probe_status is None:
        return
    settings_deepseek_probe_button.setEnabled(False)
    settings_deepseek_probe_status.setText(_tr("جارٍ فحص المفتاح وقائمة النماذج والرصيد..."))
    worker = _DeepSeekProbeWorker()
    _ACTIVE_DEEPSEEK_PROBE_WORKERS.append(worker)
    worker.signals.finished.connect(_DEEPSEEK_PROBE_CONTROLLER.finished)
    worker.signals.failed.connect(_DEEPSEEK_PROBE_CONTROLLER.failed)
    QThreadPool.globalInstance().start(worker)

def settings_accent_changed(_index):
    accent = settings_accent_combo.currentData()
    apply_luna_theme(accent=accent)


def settings_arabic_align_changed(enabled):
    PARTIAL_FEATURES.state['arabic_tts_alignment_enabled'] = bool(enabled)
    PARTIAL_FEATURES._save()
    settings_feedback.setText(_tr(
        'تم تفعيل المحاذاة العربية الاختيارية؛ ستستخدم النموذج المحلي المخزّن فقط.'
        if enabled else 'تم إيقاف المحاذاة العربية؛ سيظل WordBoundary مستخدمًا.'
    ))


def settings_avatar_performance_changed(_index=None):
    mode = str(settings_avatar_performance_combo.currentData() or 'auto').strip().lower()
    if mode not in {'auto', 'low', 'balanced', 'high'}:
        mode = 'auto'
    PARTIAL_FEATURES.state['avatar_performance_mode'] = mode
    PARTIAL_FEATURES._save()
    try:
        ram_gb = psutil.virtual_memory().total / (1024 ** 3)
    except Exception:
        ram_gb = None
    profile = resolve_profile(None if mode == 'auto' else mode, total_ram_gb=ram_gb)
    applied = ev_avatar.apply_performance_profile(profile)
    mode_label = {'low': 'اقتصادي', 'balanced': 'متوازن', 'high': 'أعلى جودة'}.get(profile.name, 'متوازن')
    settings_feedback.setText(_tr(
        f"تم تطبيق وضع أداء الأفاتار: {mode_label} · حد التحديث {applied['renderer_fps_cap']} إطار/ث."
        + (' (تلقائي)' if mode == 'auto' else '')
    ))


def settings_font_changed(_index):
    if 0 <= _index < len(FONT_SCALE_STEPS):
        apply_font_scale(FONT_SCALE_STEPS[_index])


def settings_memory_auto_changed(enabled):
    PARTIAL_FEATURES.state['memory_auto_consent'] = bool(enabled)
    PARTIAL_FEATURES._save()
    settings_feedback.setText(_tr(
        'تم تفعيل الحفظ والاسترجاع التلقائيين للذاكرة الدلالية.'
        if enabled else 'تم إيقاف الحفظ والاسترجاع التلقائيين؛ لم تُحذف الذكريات القديمة.'
    ))


def settings_privacy_changed(_index):
    mode = settings_privacy_combo.currentData()
    command = {'normal': 'عادي', 'balanced': 'متوازن', 'private': 'خاص'}.get(mode, 'عادي')
    message_input.setPlainText('الخصوصية ' + command)
    send_message()
    QTimer.singleShot(250, lambda: settings_feedback.setText(_tr('وضع الخصوصية الحالي: ' + str(PARTIAL_FEATURES.state.get('privacy_mode', 'normal')))))


def settings_provider_changed(_index):
    provider_name = settings_provider_combo.currentData()
    select_chat_provider(provider_name)
    sync_settings_provider_status()


def settings_screen_local_changed(enabled):
    PARTIAL_FEATURES.state['screen_local_view_enabled'] = bool(enabled)
    PARTIAL_FEATURES._save()
    settings_feedback.setText(_tr(
        'تم حفظ إذن فهم الشاشة المحلي؛ تحكم الوكيل سيظل يحتاج المهارة المفعّلة.'
        if enabled else 'تم إيقاف إذن فهم الشاشة المحلي.'
    ))


def settings_theme_changed(_index):
    mode = settings_theme_combo.currentData()
    if _theme_mode_actions[mode].isChecked() is False:
        _theme_mode_actions[mode].setChecked(True)
    apply_luna_theme(mode=mode)


def settings_virtual_props_changed(enabled):
    PARTIAL_FEATURES.state['virtual_props_enabled'] = bool(enabled)
    PARTIAL_FEATURES._save()
    if not enabled:
        try:
            ev_avatar.clear_virtual_prop()
        except Exception:
            pass
    settings_feedback.setText(_tr(
        'تم تفعيل الأشياء الافتراضية، وأوامر الإمساك تحتاج تأكيدًا.'
        if enabled else 'تم إيقاف الأشياء الافتراضية.'
    ))


def settings_voice_choice_changed(_index=None):
    PARTIAL_FEATURES.state['voice_name'] = str(voice_selector.currentData() or DEFAULT_VOICE)
    PARTIAL_FEATURES._save()
    settings_audio_status.setText(_tr('تم حفظ صوت LUNA للاستخدام في الردود القادمة.'))


def settings_voice_reply_changed(enabled):
    voice_reply_checkbox.setChecked(bool(enabled))


def settings_wake_changed(enabled):
    if wake_word_action.isChecked() != bool(enabled):
        wake_word_action.setChecked(bool(enabled))


def _save_persona_calibration():
    PARTIAL_FEATURES._save()
    refresh_system_prompt()
    settings_persona_status.setText(_tr('تم حفظ أسلوب شخصية LUNA وتطبيقه على المحادثات القادمة.'))


def reset_luna_personality():
    for key, value in PERSONA_DEFAULT.items():
        _persona_sliders[key].setValue(value)
    PARTIAL_FEATURES.state['persona'] = dict(PERSONA_DEFAULT)
    settings_persona_status.setText(_tr('تمت إعادة القيم الافتراضية؛ جارٍ حفظها...'))
    persona_save_timer.start()


def voice_reply_toggled(enabled):
    if enabled and PARTIAL_FEATURES.state.get('privacy_mode') == 'private':
        voice_reply_checkbox.setChecked(False)
        return
    if not enabled:
        stop_audio()


def dashboard_privacy_toggled(enabled):
    private = PARTIAL_FEATURES.state.get('privacy_mode') == 'private'
    if bool(enabled) == private:
        return
    (privacy_private_action if enabled else privacy_normal_action).trigger()
    QTimer.singleShot(250, sync_dashboard_privacy)


def dashboard_wake_toggled(enabled):
    if wake_word_action.isChecked() != bool(enabled):
        wake_word_action.trigger()


def _voice_page_wake_changed(enabled):
    if wake_word_action.isChecked() != bool(enabled):
        wake_word_action.setChecked(bool(enabled))
    _sync_voice_page_status()


def choose_voicetut_model_folder():
    selected = QFileDialog.getExistingDirectory(
        window, 'حدد مجلد checkpoint الخاص بـ VoiceTuT المصري',
        str(PARTIAL_FEATURES.state.get('voicetut_model_path', '') or Path.home())
    )
    if not selected:
        return
    status = voicetut_checkpoint_status(selected)
    if not status['ready']:
        settings_audio_status.setText(_tr(status['reason']))
        voice_pack_status_label.setText(_tr(status['reason']))
        return
    PARTIAL_FEATURES.state['voicetut_model_path'] = selected
    PARTIAL_FEATURES._save()
    os.environ['LOKY_VOICETUT_MODEL_PATH'] = selected
    voice_pack_status_label.setText(_tr('حزمة VoiceTuT جاهزة محليًا: ' + selected))
    settings_audio_status.setText(_tr('تم حفظ مجلد النموذج. لم يتم تنزيل أو رفع أي ملف.'))
    _sync_voice_page_status()


def preview_luna_voice():
    if LOK.emergency_stopped or not CAPABILITIES.enabled('voice_output'):
        settings_audio_status.setText(_tr('الرد الصوتي غير متاح حاليًا؛ راجع المهارة وإيقاف الطوارئ.'))
        return
    status = voicetut_checkpoint_status()
    voice_pack_status_label.setText(_tr(status['reason']))
    if not status['ready']:
        settings_audio_status.setText(_tr('المعاينة غير متاحة؛ اختر مجلد نموذج VoiceTuT محليًا أولًا.'))
        return
    settings_audio_status.setText(_tr('جارٍ تجهيز جملة معايرة قصيرة بالصوت المختار...'))
    speak_text('مرحبًا، أنا لونا. خلّينا نجرّب وضوح الصوت وسرعة الكلام، ونشوف حركة الفم مع الجملة دي.', force=True)


def save_agent_monitor(index):
    value = agent_monitor_combo.itemData(index)
    if value is None or int(value) < 0:
        return
    PARTIAL_FEATURES.state['computer_agent_monitor_index'] = int(value)
    try:
        PARTIAL_FEATURES._save()
    except Exception:
        pass


def _save_avatar_companion_topmost(enabled):
    PARTIAL_FEATURES.state['avatar_always_on_top'] = bool(enabled)
    try:
        PARTIAL_FEATURES._save()
    except Exception:
        pass
