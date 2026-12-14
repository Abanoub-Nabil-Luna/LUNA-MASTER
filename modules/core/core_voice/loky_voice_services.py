# -*- coding: utf-8 -*-
"""إدارة خدمات الصوت المحلية (gateway/livekit/pipecat) — بصدق كامل وبلا Qt.

الميزة: أوامر المحادثة «شغّل livekit» / «أوقف كل خدمات الصوت» توجّه الوكيل إلى
أداتين خلف الصلاحية المركزية app_control، والأداتين تديران عمليات فعلية هنا.

قواعد صارمة (مطبقة في الكود):
- لا تنزيلات ولا تثبيتات: الخدمة «مجهزة» فقط لو صاحبها حدد أمر تشغيلها في
  متغير البيئة LOKY_VOICE_<NAME>_CMD (مثال: LOKY_VOICE_GATEWAY_CMD).
  خدمة غير مجهزة تُعلَن بحقيقة كاملة وكيفية تجهيزها — لا ادعاء تشغيل.
- لا shell: الأمر يُقسَّم بـshlex ويُنفَّذ مباشرة (قائمة وسائط).
- المدير يشغّل ويوقف عمليات **بدأها هو فقط** — لا يلمس عمليات غريبة أبداً.
- كل نتيجة صادقة: running بـPID حقيقي، already_running، already_stopped،
  stop_failed مع السبب — بلا حالات وهمية.

الملكية المشتركة: كل عملية يولّدها هذا المدير تُسجَّل في سجل خدمات الصوت المشترك
(modules/voice/service_registry.py) — فلا يولّد مسار القدرات (capability runtime)
الخدمة نفسها مرة ثانية داخل عملية التطبيق، والعكس صحيح. الإيقاف يبقى للمالك وحده.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shlex
import subprocess

try:
    from modules.voice.service_registry import REGISTRY as _SHARED_REGISTRY
except ImportError:  # pragma: no cover - يشغَّل الملف مستقلًا بخط CORE فقط
    _SHARED_REGISTRY = None

_OWNER = "chat_tools"

KNOWN_SERVICES = ('gateway', 'livekit', 'pipecat')

# الحزمة المرتبطة بكل خدمة — للرسائل الإرشادية الصادقة فقط (لا تثبيت تلقائي).
_SERVICE_HINTS = {
    'gateway': {'package': 'uvicorn (fastapi)', 'env': 'LOKY_VOICE_GATEWAY_CMD',
                'example': 'python -m uvicorn gateway_app:app --port 7860'},
    'livekit': {'package': 'livekit', 'env': 'LOKY_VOICE_LIVEKIT_CMD',
                'example': 'livekit-server --dev'},
    'pipecat': {'package': 'pipecat-ai', 'env': 'LOKY_VOICE_PIPECAT_CMD',
                'example': 'python -m pipecat.runner run'},
}


class VoiceServiceError(RuntimeError):
    """قيمة غير معروفة أو استخدام خاطئ للمدير."""


def _command_from_env(service: str):
    """أمر التشغيل من متغير البيئة، أو None. سلسلة فارغة تعني «غير مجهز»."""
    env_name = 'LOKY_VOICE_' + service.upper() + '_CMD'
    raw = str(os.environ.get(env_name, '')).strip()
    if not raw:
        return None, env_name
    if os.name == 'nt':
        # Windows: backslashes في المسارات ليست محارف تهريب — posix=False ثم
        # إزالة علامات الاقتباس الالتفافية يدويًا.
        parts = [p.strip('"') for p in shlex.split(raw, posix=False)]
    else:
        parts = shlex.split(raw)
    return [p for p in parts if p], env_name


def _package_present(service: str) -> bool:
    """هل حزمة الخدمة قابلة للاستيراد؟ للإرشاد فقط — لا يثبّت شيئًا."""
    pkg = {'gateway': 'uvicorn', 'livekit': 'livekit', 'pipecat': 'pipecat'}.get(service)
    if not pkg:
        return False
    try:
        return importlib.util.find_spec(pkg) is not None
    except Exception:
        return False


class VoiceServiceManager:
    """مدير عمليات خدمات الصوت: بدء/إيقاف/حالة — بلا شبكة إلا من أوامر صاحبها."""

    def __init__(self, audit=None, *, _popen=None, _terminate=None):
        self._audit = audit if callable(audit) else None
        self._popen = _popen or subprocess.Popen
        self._terminate = _terminate or self._default_terminate
        self._procs: dict[str, subprocess.Popen] = {}
        self._logs: dict[str, object] = {}
        self._owner = _OWNER + ':' + str(id(self))

    # ---------------------------------------------------------------- أدوات داخلية
    @staticmethod
    def _default_terminate(proc) -> None:
        try:
            proc.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def _close_log(self, service: str) -> None:
        handle = self._logs.pop(service, None)
        if handle is not None:
            try:
                handle.close()
            except Exception:
                pass

    def _audit_event(self, event: str, payload: dict) -> None:
        if self._audit is None:
            return
        try:
            self._audit(event, payload)
        except Exception:
            pass

    def _alive(self, service: str):
        proc = self._procs.get(service)
        if proc is None:
            return None
        if proc.poll() is None:
            return proc
        # انتهت بنفسها — نظّف الحالة.
        self._procs.pop(service, None)
        self._close_log(service)
        return None

    def _shared_alive(self, service: str):
        """عملية حية للاسم في السجل المشترك (من أي مدير في عملية التطبيق)."""
        if _SHARED_REGISTRY is None:
            return None
        try:
            return _SHARED_REGISTRY.alive(service)
        except Exception:
            return None

    # ---------------------------------------------------------------- API
    def start(self, service: str) -> dict:
        """يبدأ الخدمة كعملية فعلية. النتيجة صادقة دائمًا — ولا يثبّت أي حزمة."""
        service = str(service or '').strip().lower()
        if service not in KNOWN_SERVICES:
            raise VoiceServiceError(
                f"خدمة غير معروفة: '{service}'. المتاح: {', '.join(KNOWN_SERVICES)}.")
        alive = self._alive(service)
        if alive is not None:
            return {'service': service, 'state': 'already_running', 'pid': alive.pid}
        shared = self._shared_alive(service)
        if shared is not None:
            # مدير آخر في عملية التطبيق نفسها شغّل الخدمة — صدقًا: هي تعمل، ولا توليد مزدوج.
            return {'service': service, 'state': 'already_running', 'pid': shared.pid}
        cmd, env_name = _command_from_env(service)
        if not cmd:
            hint = _SERVICE_HINTS[service]
            msg = (f"الخدمة '{service}' غير مجهزة: حدّد أمر تشغيلها في متغير البيئة "
                   f"{env_name} أولًا (مثال: {hint['example']}). "
                   f"الحزمة المرتبطة: {hint['package']} "
                   f"{'(مثبتة)' if _package_present(service) else '(غير مثبتة — VEIO لا يثبت حزمًا تلقائيًا)'}.")
            return {'service': service, 'state': 'not_configured', 'error': msg}
        log_dir = os.path.join(os.getcwd(), 'logs')
        try:
            os.makedirs(log_dir, exist_ok=True)
            log_handle = open(os.path.join(log_dir, f'voice_{service}.log'), 'ab')
        except Exception:
            log_handle = None
        try:
            proc = self._popen(cmd, stdout=log_handle if log_handle else subprocess.DEVNULL,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        except Exception as exc:
            self._close_log(service)
            return {'service': service, 'state': 'start_failed', 'error': f'{type(exc).__name__}: {exc}'}
        if log_handle is not None:
            self._logs[service] = log_handle
        self._procs[service] = proc
        if _SHARED_REGISTRY is not None:
            try:
                _SHARED_REGISTRY.register(service, proc, self._owner)
            except Exception:
                pass
        self._audit_event('voice_service_started', {'service': service, 'pid': proc.pid})
        return {'service': service, 'state': 'running', 'pid': proc.pid}

    def stop(self, service: str) -> dict:
        """يوقف عملية بدأها المدير فقط. لا يلمس أي عملية أخرى إطلاقًا."""
        service = str(service or '').strip().lower()
        if service == 'all':
            results = {name: self.stop(name) for name in KNOWN_SERVICES}
            return {'service': 'all', 'state': 'stopped', 'results': results}
        if service not in KNOWN_SERVICES:
            raise VoiceServiceError(
                f"خدمة غير معروفة: '{service}'. المتاح: {', '.join(KNOWN_SERVICES)} أو all.")
        alive = self._alive(service)
        if alive is None:
            shared = self._shared_alive(service)
            if shared is not None:
                return {'service': service, 'state': 'not_owned', 'pid': shared.pid,
                        'error': ('الخدمة تعمل لكنها بدأت من مدير آخر داخل VEIO '
                                  '(أدوات القدرات) — أوقفها من هناك أو أسقط كل خدمات VEIO.')}
            return {'service': service, 'state': 'already_stopped'}
        try:
            self._terminate(alive)
        except Exception as exc:
            return {'service': service, 'state': 'stop_failed',
                    'error': f'{type(exc).__name__}: {exc}', 'pid': alive.pid}
        self._procs.pop(service, None)
        self._close_log(service)
        if _SHARED_REGISTRY is not None:
            try:
                _SHARED_REGISTRY.release(service, self._owner)
            except Exception:
                pass
        self._audit_event('voice_service_stopped', {'service': service, 'pid': alive.pid})
        return {'service': service, 'state': 'stopped', 'pid': alive.pid}

    def stop_all(self) -> None:
        """للإغلاق النظيف عند خروج التطبيق — يوقف ما بدأه المدير فقط."""
        for name in list(self._procs.keys()):
            try:
                self.stop(name)
            except Exception:
                pass

    def status(self) -> dict:
        """حالة حقيقية لكل خدمة — نفس البنية التي يستهلكها لوحة الحالة."""
        out = {}
        for name in KNOWN_SERVICES:
            alive = self._alive(name)
            cmd, env_name = _command_from_env(name)
            if alive is not None:
                state, pid = 'running', alive.pid
            else:
                shared = self._shared_alive(name)
                if shared is not None:
                    state, pid = 'running', shared.pid
                elif cmd:
                    state, pid = 'configured', None
                else:
                    state, pid = 'not_configured', None
            out[name] = {'state': state, 'pid': pid, 'env': env_name,
                         'package_present': _package_present(name)}
        out['pipecat_client_url'] = str(os.environ.get('LOKY_PIPECAT_CLIENT_URL', '')).strip() or None
        return out

    def voice_services_status_text(self) -> str:
        """نفس واجهة الاستهلاك القديمة في main.py — JSON نصي."""
        return json.dumps(self.status(), ensure_ascii=False)


# ---------------------------------------------------------------- أوامر المحادثة
def match_voice_start_command(text: str):
    """«شغّل livekit: ...» / «ابدأ خدمة pipecat» → اسم الخدمة، وإلا None.

    دالة صرفة (بلا Qt/شبكة) لتُختبر مباشرة وتُستخدم في موجه الأوامر.
    """
    import re
    m = re.match(r"^(?:شغّل|شغل|ابدأ|ابدئي)\s+(?:(?:خدمة|خادم)\s+)?"
                 r"(livekit|pipecat|gateway)\s*[:：]?\s*(.*)$", str(text or '').strip())
    if not m:
        return None
    return m.group(1).lower()


def match_voice_stop_command(text: str):
    """«أوقف livekit» / «اقفل كل خدمات الصوت» → اسم الخدمة أو 'all'، وإلا None."""
    import re
    m = re.match(r"^(?:أوقف|اوقف|وقف|اقفل)\s+(?:(?:خدمة|خادم)\s+)?"
                 r"(livekit|pipecat|gateway|كل خدمات الصوت|خدمات الصوت)\s*[:：]?\s*(.*)$",
                 str(text or '').strip())
    if not m:
        return None
    name = m.group(1).strip().lower()
    return 'all' if ('خدمات الصوت' in name) else name
