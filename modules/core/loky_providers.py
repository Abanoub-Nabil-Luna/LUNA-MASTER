"""
* النموذج الحالي (Groq بالنموذج اللي في LOKY_CHAT_MODEL) هو الأول دايمًا ومبيتبدلش من غير إذنك.
* مزودين إضافيين: OpenAI، Anthropic، Gemini، Ollama (محلي) — بيشتغلوا بس لو مفتاحهم في .env
  (أو Ollama شغال)، ومفيش مفتاح بيتكتب في ملف أو لوج.
* بوابة litellm اختيارية (MIT للنواة؛ مجلد enterprise التجاري مستبعد): بتتضاف كآخر احتياط
  فقط مع LOKY_PROVIDER_BACKEND=litellm، ومفيش أي استيراد ليها من غيره.
* توجيه حسب نوع المهمة + تبديل تلقائي عند العطل/حد الاستخدام + قاطع دائرة مؤقت للمزوّد المعطّل.
* وضع الخصوصية الخاص: المحلي بس (Ollama)، ولا حاجة تتبعت للسحابة.

دور الوحدة بعد المرحلة الثانية (§8.1-8.2 من خطة التطوير):
الموجّه الإنتاجي الوحيد هو lok_model_router.ModelRouter — كل نداءات النماذج
في التشغيل تمر عبره، وقاطع الدائرة العابر للنداءات هنا دُمج فيه (_trip_breakers/
breaker_status/LOKY_PROVIDER_COOLDOWN_S). هذه الوحدة بقاءها مكون نقل مرجعي
قابل للحقن (Transport) تختبئ به اختبارات التوجيه البديلة — لا كود تشغيل يستوردها،
والحارس (test_architecture_guards) يثبّت ذلك.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable

Transport = Callable[[str, dict, dict, float], dict]


def default_transport(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    # User-Agent صريح إلزامي: Cloudflare (منهج Groq) يحجب بصمة urllib العارية
    # بـ HTTP 403 "error code: 1010" — متحقق منه فعليًا 2026-12-08. المزود يقدر
    # يعيد تعريف الـUA عبر headers لاحقًا لأنه يُمرَّر بعد القيمة الافتراضية.
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'),
                                 headers={'Content-Type': 'application/json',
                                          'User-Agent': 'LUNA-VEIO/1.0 (Windows desktop assistant)',
                                          **headers}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URLs من إعداد المستخدم)
            return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')[:600]
        raise ProviderError(f'HTTP {e.code}: {body}', status=e.code) from None
    except urllib.error.URLError as e:
        raise ProviderError(f'تعذر الاتصال: {e.reason}') from None


class ProviderError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass
class ProviderSpec:
    name: str
    kind: str                # openai | anthropic | gemini | litellm
    base_url: str
    model: str
    key_env: str = ''        # اسم متغير البيئة، مش المفتاح نفسه
    local: bool = False
    tasks: tuple[str, ...] = ()   # المهام اللي يفضّل لها (فاضي = عام)
    enabled: bool = True


def default_specs() -> list[ProviderSpec]:
    # قرار المالك D-06/1 (2026-12-05): Gemini أساسي، المحلي (ollama) أول احتياط.
    specs = [
        ProviderSpec('gemini', 'gemini', 'https://generativelanguage.googleapis.com/v1beta',
                     os.getenv('LOKY_GEMINI_MODEL', 'gemini-2.0-flash'), 'GEMINI_API_KEY', tasks=('summary', 'vision')),
        ProviderSpec('ollama', 'openai', os.getenv('LOKY_OLLAMA_URL', 'http://localhost:11434/v1'),
                     os.getenv('LOKY_OLLAMA_MODEL', 'qwen2.5:7b'), '', local=True, tasks=('fast',)),
        ProviderSpec('groq', 'openai', 'https://api.groq.com/openai/v1',
                     os.getenv('LOKY_CHAT_MODEL', 'openai/gpt-oss-20b'), 'GROQ_API_KEY'),
        ProviderSpec('openai', 'openai', 'https://api.openai.com/v1',
                     os.getenv('LOKY_OPENAI_MODEL', 'gpt-4o-mini'), 'OPENAI_API_KEY'),
        ProviderSpec('anthropic', 'anthropic', 'https://api.anthropic.com/v1',
                     os.getenv('LOKY_ANTHROPIC_MODEL', 'claude-sonnet-4-5'), 'ANTHROPIC_API_KEY', tasks=('code', 'reasoning', 'writing')),
    ]
    # بوابة litellm (MIT للنواة) — آخر احتياط فقط عند الطلب الصريح، ومفيش استيراد بدونها.
    if os.getenv('LOKY_PROVIDER_BACKEND', '').strip().lower() == 'litellm':
        specs.append(ProviderSpec(
            'litellm', 'litellm', '',
            os.getenv('LOKY_LITELLM_MODEL', 'ollama/qwen2.5:7b'), ''))
    return specs


class ProviderRouter:
    COOLDOWN_S = 60.0

    def __init__(self, specs: list[ProviderSpec] | None = None, transport: Transport | None = None,
                 env: dict | None = None, clock: Callable[[], float] = time.monotonic,
                 local_probe: Callable[[ProviderSpec], bool] | None = None,
                 litellm_completion: Callable[..., str] | None = None):
        self.specs = specs or default_specs()
        self.transport = transport or default_transport
        self.env = env if env is not None else os.environ
        self.clock = clock
        self._down_until: dict[str, float] = {}
        self._local_probe = local_probe
        self._litellm_completion = litellm_completion
        self.stats: dict[str, dict[str, Any]] = {}

    # ---- التوفر
    def _key(self, spec: ProviderSpec) -> str:
        return (self.env.get(spec.key_env, '') or '').strip() if spec.key_env else ''

    def available(self, spec: ProviderSpec, allow_cloud: bool = True) -> bool:
        if not spec.enabled:
            return False
        if not allow_cloud and not spec.local:
            return False
        if spec.kind == 'litellm':
            # بوابة litellm تقرأ مفاتيح env بنفسها عند الاستدعاء حسب بادئة الموديل؛
            # التفعيل الصريح هو البوابة، وفشل الاستدعاء الفعلي يمر بقاطع الدائرة.
            return True
        if spec.local:
            return self._local_probe(spec) if self._local_probe else True
        return bool(self._key(spec))

    def candidates(self, task: str = 'chat', allow_cloud: bool = True) -> list[ProviderSpec]:
        """الترتيب: الأساسي (groq) أولًا للمهام العامة؛ للمهام المتخصصة: اللي مخصص لها قبل، وبعدها الباقي."""
        now = self.clock()
        pool = [s for s in self.specs if self.available(s, allow_cloud) and self._down_until.get(s.name, 0) <= now]
        if not pool:  # لو الكل واقع، جرّب برضه بدل ما نفشل فورًا
            pool = [s for s in self.specs if self.available(s, allow_cloud)]
        primary = self.specs[0].name
        if task in ('chat', ''):
            pool.sort(key=lambda s: 0 if s.name == primary else (2 if s.local else 1))
        else:
            pool.sort(key=lambda s: (0 if task in s.tasks else (1 if s.name == primary else 2 if not s.local else 3)))
        return pool

    # ---- المحادثة
    def chat(self, messages: list[dict], task: str = 'chat', allow_cloud: bool = True,
             temperature: float = 0.7, max_tokens: int = 2048, timeout: float = 60.0) -> tuple[str, str]:
        """يرجّع (نص الرد، اسم المزوّد). يبدّل تلقائيًا عند الأعطال. يرفع ProviderError لو الكل فشل."""
        errors: list[str] = []
        for spec in self.candidates(task, allow_cloud):
            try:
                text = self._call(spec, messages, temperature, max_tokens, timeout)
                if not text.strip():
                    raise ProviderError('رد فاضي')
                self._ok(spec.name)
                return text, spec.name
            except Exception as error:  # noqa: BLE001
                msg = self._scrub(str(error))
                errors.append(f'{spec.name}: {msg[:200]}')
                self._fail(spec.name, getattr(error, 'status', None), msg)
        if not errors:
            raise ProviderError('مفيش مزوّد متاح (راجع المفاتيح في .env أو وضع الخصوصية).')
        raise ProviderError(' | '.join(errors))

    def _scrub(self, text: str) -> str:
        for spec in self.specs:
            key = self._key(spec)
            if key and len(key) > 6:
                text = text.replace(key, '***')
        return text

    def _ok(self, name: str) -> None:
        st = self.stats.setdefault(name, {'ok': 0, 'fail': 0, 'last_error': ''})
        st['ok'] += 1
        self._down_until.pop(name, None)

    def _fail(self, name: str, status: int | None, msg: str) -> None:
        st = self.stats.setdefault(name, {'ok': 0, 'fail': 0, 'last_error': ''})
        st['fail'] += 1
        st['last_error'] = msg[:200]
        # 401/403 = مفتاح غلط: ساعة. 429/5xx/شبكة: دقيقة. أخطاء الحجم/الطلب (400/413): مش ذنب المزوّد.
        if status in (400, 413):
            return
        self._down_until[name] = self.clock() + (3600.0 if status in (401, 403) else self.COOLDOWN_S)

    def _call(self, spec: ProviderSpec, messages: list[dict], temperature: float, max_tokens: int, timeout: float) -> str:
        key = self._key(spec)
        if spec.kind == 'litellm':
            try:
                from loky_litellm_backend import completion as litellm_completion
            except ImportError as exc:
                raise ProviderError('litellm غير مثبت (requirements-optional.txt).') from exc
            call = self._litellm_completion or litellm_completion
            return call(spec.model, messages, temperature=temperature, max_tokens=max_tokens, timeout=timeout)
        if spec.kind == 'openai':
            headers = {'Authorization': f'Bearer {key}'} if key else {}
            data = self.transport(spec.base_url.rstrip('/') + '/chat/completions', headers,
                                  {'model': spec.model, 'messages': messages, 'temperature': temperature,
                                   'max_tokens': max_tokens}, timeout)
            return ((data.get('choices') or [{}])[0].get('message') or {}).get('content') or ''
        if spec.kind == 'anthropic':
            system = '\n\n'.join(str(m['content']) for m in messages if m.get('role') == 'system')
            turns = [{'role': m['role'], 'content': str(m['content'])} for m in messages if m.get('role') in ('user', 'assistant')]
            turns = _merge_same_role(turns)
            payload = {'model': spec.model, 'max_tokens': max_tokens, 'temperature': min(temperature, 1.0), 'messages': turns}
            if system:
                payload['system'] = system
            data = self.transport(spec.base_url.rstrip('/') + '/messages',
                                  {'x-api-key': key, 'anthropic-version': '2023-06-01'}, payload, timeout)
            return ''.join(b.get('text', '') for b in data.get('content', []) if b.get('type') == 'text')
        if spec.kind == 'gemini':
            system = '\n\n'.join(str(m['content']) for m in messages if m.get('role') == 'system')
            contents = [{'role': 'model' if m['role'] == 'assistant' else 'user', 'parts': [{'text': str(m['content'])}]}
                        for m in messages if m.get('role') in ('user', 'assistant')]
            payload: dict[str, Any] = {'contents': contents,
                                       'generationConfig': {'temperature': temperature, 'maxOutputTokens': max_tokens}}
            if system:
                payload['systemInstruction'] = {'parts': [{'text': system}]}
            url = f"{spec.base_url.rstrip('/')}/models/{spec.model}:generateContent"
            data = self.transport(url, {'x-goog-api-key': key}, payload, timeout)  # المفتاح في الهيدر مش الرابط
            parts = (((data.get('candidates') or [{}])[0].get('content') or {}).get('parts')) or []
            return ''.join(p.get('text', '') for p in parts)
        raise ProviderError(f'نوع مزوّد مش معروف: {spec.kind}')

    # ---- تقرير
    def status_report(self, allow_cloud: bool = True) -> str:
        now = self.clock()
        rows = []
        for s in self.specs:
            if not s.enabled:
                state = 'متوقف'
            elif not allow_cloud and not s.local:
                state = 'محجوب (وضع الخصوصية)'
            elif not self.available(s, allow_cloud):
                state = 'مفيش مفتاح في .env' if not s.local else 'مش شغال'
            elif self._down_until.get(s.name, 0) > now:
                state = f'معطّل مؤقتًا ({int(self._down_until[s.name] - now)}ث)'
            else:
                state = 'جاهز'
            st = self.stats.get(s.name, {})
            rows.append(f"• {s.name} ({s.model}) — {state}" + (f" | نجح {st.get('ok', 0)} / فشل {st.get('fail', 0)}" if st else ''))
        return 'المزودين:\n' + '\n'.join(rows) + '\n(المزوّد الأول هو النموذج الحالي ومبيتغيرش من غير إذنك.)'


def _merge_same_role(turns: list[dict]) -> list[dict]:
    out: list[dict] = []
    for t in turns:
        if out and out[-1]['role'] == t['role']:
            out[-1]['content'] += '\n\n' + t['content']
        else:
            out.append(dict(t))
    if out and out[0]['role'] != 'user':
        out.insert(0, {'role': 'user', 'content': '(بداية المحادثة)'})
    return out
