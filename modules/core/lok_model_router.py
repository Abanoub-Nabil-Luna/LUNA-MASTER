"""
The default remains the existing Groq deployment and model. Other providers are
opt-in through environment variables; secrets are never written to project JSON.
"""
from __future__ import annotations

import json
import ipaddress
import threading
import time
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterable


class ModelRouterError(RuntimeError):
    """Safe, user-facing provider error with secrets removed."""
    def __init__(self, message: str, *, detail: str = ""):
        super().__init__(message)
        # الجسم الخام الكامل للاستجابة (بلا روابط أو مفاتيح) — للمعالجة الداخلية فقط.
        self.detail = detail


class ModelRouter:
    PROVIDER_ALIASES = {
        "groq": "groq", "openai": "openai", "anthropic": "anthropic",
        "claude": "anthropic", "gemini": "gemini", "google": "gemini",
        "ollama": "ollama", "nvidia": "nvidia", "nvidia-nim": "nvidia", "nemotron": "nvidia",
    }
    DEFAULTS = {
        "groq": ("openai/gpt-oss-20b", "https://api.groq.com/openai/v1"),
        "openai": ("gpt-4o-mini", "https://api.openai.com/v1"),
        "anthropic": ("claude-3-5-haiku-latest", "https://api.anthropic.com/v1"),
        "gemini": ("gemini-3.8-flash", "https://generativelanguage.googleapis.com/v1beta"),
        "ollama": ("llama3.2", "http://127.0.0.1:11434"),
        "nvidia": ("nvidia/nemotron-3-ultra-550b-a55b", "https://integrate.api.nvidia.com/v1"),
    }
    KEY_ENVS = {
        "groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
    }
    PROVIDER_ENV_MODELS = {
        "groq": "LOKY_GROQ_MODEL", "openai": "LOKY_OPENAI_MODEL",
        "anthropic": "LOKY_ANTHROPIC_MODEL", "gemini": "LOKY_GEMINI_MODEL",
        "ollama": "LOKY_OLLAMA_MODEL", "nvidia": "LOKY_NVIDIA_MODEL",
    }
    PROVIDER_ENV_ENDPOINTS = {
        "groq": "LOKY_GROQ_BASE_URL", "openai": "LOKY_OPENAI_BASE_URL",
        "anthropic": "LOKY_ANTHROPIC_BASE_URL", "gemini": "LOKY_GEMINI_BASE_URL",
        "ollama": "LOKY_OLLAMA_BASE_URL", "nvidia": "LOKY_NVIDIA_BASE_URL",
    }

    def __init__(self, provider: str = "groq", model: str | None = None,
                 endpoint: str | None = None, api_key_env: str | None = None,
                 timeout: int = 45, fallbacks: Iterable[str] | None = None):
        self.configure(provider, model, endpoint, api_key_env)
        self.timeout = max(10, min(int(timeout), 180))
        self.fallbacks = []
        for fallback in (fallbacks or []):
            name = self.normalize_provider(fallback)
            if name != self.provider and name not in self.fallbacks:
                self.fallbacks.append(name)
        self.last_used_provider = self.provider
        self.last_used_model = self.model
        self.last_fallback_used = False
        self._down_until: dict[str, float] = {}   # قاطع الدائرة: مزود هابط حتى وقتٍ ما
        self._tls = threading.local()      # purpose/timeout لكل خيط (الكمبيوتر والموبايل بيستخدموا نفس الراوتر)
        self._thinking_variant: dict[str, Any] = {}   # أنهي إعداد thinking بيقبله كل موديل Gemini
        self.timings: list[dict[str, Any]] = []        # آخر الطلبات: مين رد وبعد قد إيه (للتشخيص)

    @classmethod
    def from_env(cls) -> "ModelRouter":
        # قرار المالك D-06/1 (2026-12-05): Gemini أساسي + محلي احتياط.
        provider = os.getenv("LOKY_PROVIDER", "gemini")
        timeout = os.getenv("LOKY_PROVIDER_TIMEOUT", "45")
        # The user authorized Gemini as the Groq backup in the project setup.
        # Use it by default for Groq failures, but only when its key is present.
        raw_fallbacks = os.getenv("LOKY_PROVIDER_FALLBACKS")
        if raw_fallbacks is None or not raw_fallbacks.strip():
            p_ = str(provider).strip().lower()
            raw_fallbacks = {"gemini": "ollama,groq", "groq": "gemini"}.get(p_, "")
        elif raw_fallbacks.strip().lower() in {"none", "off", "disabled"}:
            raw_fallbacks = ""
        fallbacks = []
        for item in raw_fallbacks.split(","):
            item = item.strip()
            if not item:
                continue
            try:
                fallbacks.append(cls.normalize_provider(item))
            except ValueError:
                # Ignore an invalid optional failover entry; primary remains unchanged.
                continue
        return cls(provider=provider, timeout=int(timeout) if timeout.isdigit() else 45,
                   fallbacks=fallbacks)

    @classmethod
    def normalize_provider(cls, provider: str) -> str:
        name = str(provider or "").strip().lower()
        if name not in cls.PROVIDER_ALIASES:
            raise ValueError(f"المزود غير مدعوم: {provider}. المتاح: Groq وOpenAI وAnthropic وGemini وOllama وNVIDIA NIM (Nemotron).")
        return cls.PROVIDER_ALIASES[name]

    def configure(self, provider: str, model: str | None = None,
                  endpoint: str | None = None, api_key_env: str | None = None) -> None:
        self.provider = self.normalize_provider(provider)
        default_model, default_endpoint = self.DEFAULTS[self.provider]
        model_env = self.PROVIDER_ENV_MODELS[self.provider]
        endpoint_env = self.PROVIDER_ENV_ENDPOINTS[self.provider]
        # LOKY_CHAT_MODEL remains the backwards-compatible override for Groq.
        legacy_model = os.getenv("LOKY_CHAT_MODEL") if self.provider == "groq" else None
        configured_model = os.getenv(model_env, "").strip()
        # Migrate the retired Gemini text-model setting found in older .env files.
        if self.provider == "gemini" and configured_model == "gemini-2.5-flash":
            configured_model = default_model
            os.environ[model_env] = default_model
        selected_model = str(model or configured_model or legacy_model or default_model).strip()
        if self.provider == "gemini" and selected_model == "gemini-2.5-flash":
            selected_model = default_model
        self.model = selected_model
        self.endpoint = str(endpoint or os.getenv(endpoint_env) or default_endpoint).rstrip("/")
        if not self.endpoint.startswith(("https://", "http://")):
            raise ValueError("عنوان API يجب أن يبدأ بـ https:// أو http://")
        if self.provider == "ollama" and not self._is_local_ollama_endpoint(self.endpoint):
            raise ValueError(
                "Ollama في LUNA يجب أن يعمل على localhost أو loopback فقط؛ "
                "العنوان البعيد لا يُقبل كمزود محلي."
            )
        self.api_key_env = str(api_key_env or self.KEY_ENVS.get(self.provider, "")).strip()
        if self.provider != "ollama" and not self.api_key_env:
            self.api_key_env = self.KEY_ENVS[self.provider]

    @staticmethod
    def _is_local_ollama_endpoint(endpoint: str) -> bool:
        """Only a loopback HTTP Ollama endpoint may be treated as a local provider."""
        try:
            parsed = urllib.parse.urlsplit(str(endpoint or ""))
            host = (parsed.hostname or "").strip().lower()
            _ = parsed.port  # validate malformed/out-of-range ports
            try:
                is_loopback = ipaddress.ip_address(host).is_loopback
            except ValueError:
                is_loopback = host == "localhost"
            return bool(
                parsed.scheme.lower() == "http"
                and is_loopback
                and parsed.username is None
                and parsed.password is None
                and not parsed.query
                and not parsed.fragment
                and parsed.path in ("", "/")
            )
        except (TypeError, ValueError):
            return False

    def api_key(self, provider: str | None = None) -> str:
        name = provider or self.provider
        env_name = self.api_key_env if name == self.provider else self.KEY_ENVS.get(name, "")
        return os.getenv(env_name, "").strip() if env_name else ""

    def _task_provider(self, purpose: str) -> str | None:
        raw = os.getenv("LOKY_TASK_PROVIDER_MAP", "").strip()
        if not raw:
            return None
        try:
            mapping = json.loads(raw)
            if not isinstance(mapping, dict) or purpose not in mapping:
                return None
            return self.normalize_provider(mapping[purpose])
        except Exception:
            # Bad optional routing data must never prevent the default provider from working.
            return None

    def is_ready(self, purpose: str | None = None, *, allow_cloud: bool = True) -> bool:
        selected = self._task_provider(purpose or "") or self.provider
        local_ollama_ready = (
            "ollama" == selected or "ollama" in self.fallbacks
        ) and self._is_local_ollama_endpoint(self._endpoint_for("ollama"))
        if not allow_cloud:
            # Privacy mode is a hard local-only route, not merely a UI preference.
            return bool(local_ollama_ready)
        if selected == "ollama":
            return bool(local_ollama_ready)
        if selected == self.provider and self.api_key():
            return True
        env_name = self.KEY_ENVS.get(selected, "")
        if env_name and os.getenv(env_name, "").strip():
            return True
        # Only the explicitly agreed/configured fallback list is considered.
        return bool(local_ollama_ready) or any(
            p != "ollama" and bool(os.getenv(self.KEY_ENVS.get(p, ""), "").strip())
            for p in self.fallbacks
        )

    def status(self) -> dict[str, Any]:
        return {"provider": self.provider, "model": self.model,
                "endpoint": self.endpoint, "ready": self.is_ready(),
                "key_env": self.api_key_env or None,
                "cooldowns": self.breaker_status()}

    def complete(self, messages: list[dict[str, Any]], *, temperature: float = 0.7,
                 max_tokens: int = 2048, purpose: str = "chat",
                 allow_cloud: bool = True) -> str:
        """Run a chat completion and return only the generated text.

        For callers that need visible provider information, use complete_with_info().
        """
        return self.complete_with_info(messages, temperature=temperature,
                                       max_tokens=max_tokens, purpose=purpose,
                                       allow_cloud=allow_cloud)["text"]

    def complete_with_info(self, messages: list[dict[str, Any]], *, temperature: float = 0.7,
                           max_tokens: int = 2048, purpose: str = "chat",
                           allow_cloud: bool = True) -> dict[str, Any]:
        """Complete a request and report the provider actually used.

        A fallback is attempted only if it is explicitly configured (Gemini is the
        agreed Groq fallback) and has the required credential or local endpoint.
        Secrets are never returned in this metadata.
        """
        primary = self.provider
        task_provider = self._task_provider(purpose)
        first = task_provider or primary
        providers = [first]
        if primary != first:
            providers.append(primary)
        providers.extend(p for p in self.fallbacks if p not in providers)
        errors: list[str] = []
        attempts: list[dict[str, Any]] = []
        started = time.monotonic()
        plan: list[tuple[str, str, str, str]] = []   # (provider, model, endpoint, key)
        for provider in providers:
            model = self.model if provider == primary else self._model_for(provider)
            endpoint = self.endpoint if provider == primary else self._endpoint_for(provider)
            if provider == "ollama" and not self._is_local_ollama_endpoint(endpoint):
                errors.append("ollama: تم رفض العنوان لأن Ollama يجب أن يكون على localhost أو loopback.")
                continue
            key_env = self.api_key_env if provider == primary else self.KEY_ENVS.get(provider, "")
            key = os.getenv(key_env, "").strip() if key_env else ""
            if provider != "ollama" and not key:
                errors.append(f"{provider}: لم يُستخدم لأن المفتاح {key_env or 'API'} غير مضبوط.")
                continue
            for candidate in self._model_chain(provider, model):
                plan.append((provider, candidate, endpoint, key))
        # موديل Google قالت عليه «no longer available» ما نضيّعش وقت نجرّبه تاني في نفس الجلسة
        alive = [p for p in plan if (p[0], p[1]) not in self._dead_models]
        plan = alive or plan
        # قاطع الدائرة العابر للنداءات (نقطة القوة المدموجة من ProviderRouter):
        # مزود فشل فشلًا كاملًا مؤقتًا في نداء سابق يأخذ مدة راحة — ما لم يهبط
        # كل المسارات، فنجرّب الجميع بدل ما نفشل فورًا.
        now = time.monotonic()
        providers_in_plan = dict.fromkeys(candidate[0] for candidate in plan)
        cooling = [name for name in providers_in_plan if self._down_until.get(name, 0) > now]
        if cooling and len(cooling) < len(providers_in_plan):
            plan = [candidate for candidate in plan if self._down_until.get(candidate[0], 0) <= now]
        has_images = any(isinstance(m, dict) and m.get("images") for m in messages)
        if has_images and not allow_cloud:
            raise ModelRouterError(
                "وضع الخصوصية الخاص يمنع إرسال الصور للسحابة؛ تحليل الصور محليًا غير مهيأ في موجّه النماذج الحالي."
            )
        if has_images:
            plan = [c for c in plan if c[0] == "gemini"]      # الصور بتتفهم بـ Gemini بس
            if not plan:
                raise ModelRouterError("فهم الصور محتاج مفتاح Gemini (GEMINI_API_KEY) في .env. " + " | ".join(errors))
        if not allow_cloud:
            # Even if task routing prefers a cloud provider, discard every cloud endpoint.
            plan = [candidate for candidate in plan if candidate[0] == "ollama"]
            if not plan:
                raise ModelRouterError(
                    "وضع الخصوصية الخاص لا يسمح بمزود سحابي، ولا يوجد مسار Ollama محلي مُعدّ ضمن البدائل."
                )
        budget = self._reply_budget()
        if purpose == "chat" and budget > 0 and plan:
            try:
                return self._race(plan, messages, temperature, max_tokens, purpose, primary,
                                  errors, attempts, started, budget)
            except ModelRouterError:
                self._trip_breakers(attempts)
                raise
        auth_failed_providers: set[str] = set()
        for position, (provider, model, endpoint, key) in enumerate(plan):
            if provider in auth_failed_providers:
                continue
            last = position == len(plan) - 1
            # لو فيه بديل بعده، ما نستناش مهلة كاملة على مزود بطيء/معلّق
            per_try = self.STUDY_ATTEMPT_TIMEOUT if purpose == "study" else self.ATTEMPT_TIMEOUT
            self._tls.timeout = max(self.timeout, per_try) if purpose == "study" and last else (
                self.timeout if last else min(self.timeout, per_try))
            self._tls.purpose = purpose
            t0 = time.monotonic()
            try:
                try:
                    result = self._request(provider, model, endpoint, key, messages,
                                           temperature, max_tokens)
                except Exception as first_exc:
                    # ازدحام لحظي (503): إعادة محاولة واحدة قصيرة على نفس الموديل (429 ننتقل للبديل فورًا)
                    if self._is_transient_overload(str(first_exc)) and self.OVERLOAD_RETRY_DELAY > 0:
                        time.sleep(self.OVERLOAD_RETRY_DELAY)
                        result = self._request(provider, model, endpoint, key, messages,
                                               temperature, max_tokens)
                    else:
                        raise
                if not str(result or "").strip():
                    raise ModelRouterError("المزود أرجع استجابة فارغة.")
                took = time.monotonic() - t0
                attempts.append({"provider": provider, "model": model, "seconds": round(took, 2), "error": ""})
                self._record_timing(purpose, attempts, time.monotonic() - started, ok=True)
                self.last_used_provider = provider
                self.last_used_model = model
                self.last_fallback_used = provider != primary
                return {
                    "text": str(result).strip(),
                    "provider": provider,
                    "model": model,
                    "fallback_used": provider != primary,
                    "model_fallback_used": provider == primary and model != self.model,
                    "primary_provider": primary,
                    "seconds": round(time.monotonic() - started, 2),
                }
            except Exception as exc:
                reason = self._safe_error(exc)
                attempts.append({"provider": provider, "model": model,
                                 "seconds": round(time.monotonic() - t0, 2), "error": reason[:120]})
                errors.append(f"{provider}: {reason}")
                if "HTTP 404" in reason and ("no longer available" in reason or "NOT_FOUND" in reason):
                    self._dead_models.add((provider, model))
                if self._is_provider_auth_error(reason):
                    # Skip subsequent model aliases from this provider, but keep
                    # trying other explicitly configured providers in the plan.
                    auth_failed_providers.add(provider)
                # Continue only through the explicitly configured provider/model order.
                continue
        self._trip_breakers(attempts)
        self._record_timing(purpose, attempts, time.monotonic() - started, ok=False)
        raise ModelRouterError(self._friendly_failure(errors, attempts))

    ATTEMPT_TIMEOUT = 40
    STUDY_ATTEMPT_TIMEOUT = 75      # حل المسائل بتفكير كامل: وقت أطول لأن الدقة أهم
    HEDGE_DELAY = 1.5            # لو الموديل الأول ما ردّش خلال كده، نبدأ البديل بالتوازي

    @staticmethod
    def _hard_limit() -> float:
        """أقصى انتظار فعلي قبل ما نقول «فشل» (LOKY_REPLY_HARD_LIMIT، الافتراضي 60 ثانية).
        الـ5 ثواني (LOKY_REPLY_BUDGET) هدف سرعة بس: لو عدّى، بنستنى الرد الكامل بدل رسالة خطأ."""
        try:
            return max(10.0, float(os.getenv("LOKY_REPLY_HARD_LIMIT", "60")))
        except ValueError:
            return 60.0

    @staticmethod
    def _reply_budget() -> float:
        """هدف سرعة الشات بالثواني (LOKY_REPLY_BUDGET، الافتراضي 5؛ 0 أو off = من غير سباق). مش حد قاطع: انظر _hard_limit."""
        raw = os.getenv("LOKY_REPLY_BUDGET", "5").strip().lower()
        if raw in ("0", "off", "none", "disabled", ""):
            return 0.0
        try:
            return max(1.0, float(raw))
        except ValueError:
            return 5.0

    def _race(self, plan, messages, temperature, max_tokens, purpose, primary,
              errors, attempts, started, budget):
        """سباق: أول موديل يبدأ فورًا، والبدائل تبدأ بالتوازي بعد HEDGE_DELAY (أو فور فشل اللي قبلها)،
        وأول رد ناجح يكسب. الأهم إن الرد يوصل كامل: بنستنى لحد الحد الصلب (60ث) ونعيد جولة عند الزحمة."""
        import concurrent.futures as cf
        hard = max(self._hard_limit(), budget)
        deadline = started + hard
        rounds_left = 1           # لو كل المحاولات فشلت لسبب مؤقت (زحمة/بطء) نعيد الدورة مرة
        try:
            hedge = float(os.getenv("LOKY_HEDGE_DELAY", self.HEDGE_DELAY))
        except ValueError:
            hedge = self.HEDGE_DELAY
        pool = cf.ThreadPoolExecutor(max_workers=len(plan) * 2, thread_name_prefix="loky-race")

        def work(candidate):
            provider, model, endpoint, key = candidate
            self._tls.timeout = max(1.0, deadline - time.monotonic())
            self._tls.purpose = purpose
            t0 = time.monotonic()
            try:
                result = self._request(provider, model, endpoint, key, messages, temperature, max_tokens)
                if not str(result or "").strip():
                    raise ModelRouterError("المزود أرجع استجابة فارغة.")
                return candidate, str(result).strip(), None, time.monotonic() - t0
            except Exception as exc:  # noqa: BLE001
                return candidate, None, self._safe_error(exc), time.monotonic() - t0

        pending: dict = {}
        nxt = 0
        auth_failed_providers: set[str] = set()

        def launch():
            nonlocal nxt
            while nxt < len(plan) and plan[nxt][0] in auth_failed_providers:
                nxt += 1
            if nxt >= len(plan):
                return
            cand = plan[nxt]
            nxt += 1
            pending[pool.submit(work, cand)] = (cand, time.monotonic())

        launch()
        winner = None
        while pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            wait_for = min(remaining, hedge) if nxt < len(plan) else remaining
            done, _ = cf.wait(list(pending), timeout=wait_for, return_when=cf.FIRST_COMPLETED)
            for fut in done:
                pending.pop(fut)
                cand, text, err, took = fut.result()
                provider, model = cand[0], cand[1]
                if err is None:
                    attempts.append({"provider": provider, "model": model, "seconds": round(took, 2), "error": ""})
                    if winner is None:
                        winner = (cand, text)
                else:
                    attempts.append({"provider": provider, "model": model, "seconds": round(took, 2), "error": err[:120]})
                    errors.append(f"{provider}: {err}")
                    if self._is_provider_auth_error(err):
                        auth_failed_providers.add(provider)
                    if "HTTP 404" in err and ("no longer available" in err or "NOT_FOUND" in err):
                        self._dead_models.add((provider, model))
            if winner:
                break
            if nxt < len(plan) and (not pending or not done):
                launch()                       # فشل اللي قبله أو عدّى وقت الانتظار => ابدأ البديل
            elif (not pending and nxt >= len(plan) and rounds_left > 0 and deadline - time.monotonic() > 4):
                failed_now = [a["error"] for a in attempts if a.get("error")]
                if failed_now and all(self._is_transient_overload(e) or "Timeout" in e or "تعذر الاتصال" in e for e in failed_now):
                    rounds_left -= 1           # زحمة/بطء مؤقت: ثانية ونص راحة وجولة تانية بدل رسالة خطأ
                    time.sleep(1.5)
                    nxt = 0
                    launch()
        pool.shutdown(wait=False, cancel_futures=True)
        total = time.monotonic() - started
        if winner:
            (provider, model, _e, _k), text = winner
            self._record_timing(purpose, attempts, total, ok=True)
            self.last_used_provider, self.last_used_model = provider, model
            self.last_fallback_used = provider != primary
            return {"text": text, "provider": provider, "model": model,
                    "fallback_used": provider != primary,
                    "model_fallback_used": provider == primary and model != self.model,
                    "primary_provider": primary, "seconds": round(total, 2)}
        for cand, t_start in pending.values():          # لسه شغّالين لما الميزانية خلصت
            attempts.append({"provider": cand[0], "model": cand[1],
                             "seconds": round(time.monotonic() - t_start, 2),
                             "error": "TimeoutError: تعدّى ميزانية الرد"})
            errors.append(f"{cand[0]}: تعدّى ميزانية الرد ({hard:g}ث)")
        self._record_timing(purpose, attempts, total, ok=False)
        raise ModelRouterError(self._friendly_failure(errors, attempts, hard))
    OVERLOAD_RETRY_DELAY = 1.5
    _dead_models: set = set()

    def _breaker_cooldown(self) -> float:
        """مدة راحة قاطع الدائرة (LOKY_PROVIDER_COOLDOWN_S، الافتراضي 60 ثانية)."""
        try:
            return max(0.0, float(os.getenv("LOKY_PROVIDER_COOLDOWN_S", "60")))
        except ValueError:
            return 60.0

    def _trip_breakers(self, attempts: list[dict[str, Any]]) -> None:
        """فتح قاطع الدائرة: مزود فشلت كل محاولاته في النداء فشلًا مؤقتًا (زحمة/بطء/انقطاع)
        يأخذ مدة راحة قبل أي نداء جديد — كي لا يُزاحم مزود هابط في كل رسالة.
        أخطاء المصادقة والمفاتيح الناقصة لا تُفتح لها راحة (تُصلَح بالإعداد وتُكتشف فورًا)."""
        by_provider: dict[str, list[str]] = {}
        for attempt in attempts or []:
            by_provider.setdefault(str(attempt.get("provider") or ""), [])
            by_provider[attempt.get("provider") or ""].append(str(attempt.get("error") or ""))
        cooldown = self._breaker_cooldown()
        now = time.monotonic()
        for provider, errs in by_provider.items():
            if not provider or not errs:
                continue
            if all(errs) and all(self._is_overload(e) or "Timeout" in e or "تعذر الاتصال" in e for e in errs):
                self._down_until[provider] = now + cooldown

    def breaker_status(self) -> dict[str, float]:
        """المزودون في فترة راحة قاطع الدائرة والثواني المتبقية — للتشخيص بلا أسرار."""
        now = time.monotonic()
        return {provider: round(remaining - now, 1)
                for provider, remaining in self._down_until.items() if remaining > now}

    @staticmethod
    def _is_transient_overload(text: str) -> bool:
        t = str(text)
        return "HTTP 503" in t or "high demand" in t or "UNAVAILABLE" in t

    @staticmethod
    def _is_overload(text: str) -> bool:
        t = str(text)
        return "HTTP 503" in t or "HTTP 429" in t or "high demand" in t or "UNAVAILABLE" in t

    @staticmethod
    def _is_provider_auth_error(text: str) -> bool:
        """A rejected provider credential/access grant will not improve with another model ID."""
        message = str(text).upper()
        return "HTTP 401" in message or "HTTP 403" in message

    def _friendly_failure(self, errors: list[str], attempts: list[dict[str, Any]], budget: float = 0) -> str:
        """رسالة مفهومة بدل JSON الخام؛ التفاصيل التقنية بتتقص وبتفضل في آخر الرسالة."""
        tried = [a for a in attempts if a.get("error")]
        detail = " | ".join(e[:160] for e in errors)
        if budget and any("ميزانية الرد" in a["error"] for a in tried):
            return (f"تعذر إكمال الطلب: الموديل ما ردّش خلال {budget:g} ثانية (غالبًا بطء نت أو ضغط عند المزود). "
                    "ابعت تاني، أو زوّد الانتظار بـ LOKY_REPLY_HARD_LIMIT في .env. | " + detail)
        if tried and all(self._is_overload(a["error"]) for a in tried):
            names = "، ".join(dict.fromkeys(f"{a['provider']}/{a['model']}" for a in tried))
            return ("تعذر إكمال الطلب: سيرفر الموديل مزدحم دلوقتي (503) وجرّبت " + names +
                    " وكلهم مشغولين. ده مؤقت من عند المزود، ابعت رسالتك تاني بعد شوية. "
                    "(تقدر تضيف مفتاح مزود تاني زي Groq أو OpenAI في .env كبديل أوتوماتيك.) | " + detail)
        return "تعذر إكمال الطلب. " + detail


    def _model_chain(self, provider: str, model: str) -> list[str]:
        """موديل المزود + بدائل Gemini السريعة لو الموديل مزدحم (503/429) بدل ما المستخدم يستنى ويشوف خطأ."""
        chain = [model]
        if provider == "gemini":
            raw = os.getenv("LOKY_GEMINI_FALLBACK_MODELS")
            raw = "gemini-3.5-flash-lite" if raw is None else raw
            if raw.strip().lower() not in ("", "none", "off", "disabled"):
                for item in raw.split(","):
                    item = item.strip()
                    if item and item not in chain:
                        chain.append(item)
        return chain

    def _record_timing(self, purpose: str, attempts: list[dict[str, Any]], total: float, ok: bool):
        self.timings.append({"time": time.strftime("%H:%M:%S"), "purpose": purpose, "ok": ok,
                             "total": round(total, 2), "attempts": attempts})
        del self.timings[:-30]

    def timing_report(self) -> str:
        """تقرير مفهوم بسرعة آخر الردود (أمر: «سرعة الرد»)."""
        rows = [t for t in self.timings if t["purpose"] == "chat"] or self.timings
        if not rows:
            return "لسه مفيش ردود اتقاسوا في الجلسة دي. ابعت رسالة وارجع اسأل «سرعة الرد»."
        done = [t["total"] for t in rows if t["ok"]]
        lines = []
        if done:
            lines.append(f"آخر {len(done)} رد ناجح: المتوسط {sum(done) / len(done):.1f} ث، الأبطأ {max(done):.1f} ث، الأسرع {min(done):.1f} ث.")
        failed = [t for t in rows if not t["ok"]]
        if failed:
            lines.append(f"فشل كلي: {len(failed)} طلب.")
        lines.append("آخر 5 طلبات:")
        for t in rows[-5:]:
            path = " ← ".join(f"{a['provider']}/{a['model']} {a['seconds']}ث" + (f" ✗({a['error'][:40]})" if a['error'] else "")
                              for a in t["attempts"])
            lines.append(f"• {t['time']} {'✓' if t['ok'] else '✗'} {t['total']}ث — {path}")
        slow = [a for t in rows[-10:] for a in t["attempts"] if a["error"] and a["seconds"] >= self.ATTEMPT_TIMEOUT - 1]
        if slow:
            lines.append("ملاحظة: في محاولات استنّت لحد المهلة؛ ده معناه بطء أو انقطاع في الإنترنت أو عند المزود، مش في LOKY.")
        return "\n".join(lines)

    def _model_for(self, provider: str) -> str:
        env_name = self.PROVIDER_ENV_MODELS[provider]
        return os.getenv(env_name, "").strip() or self.DEFAULTS[provider][0]

    def _endpoint_for(self, provider: str) -> str:
        env_name = self.PROVIDER_ENV_ENDPOINTS[provider]
        return os.getenv(env_name, "").strip().rstrip("/") or self.DEFAULTS[provider][1]

    def _post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json", "User-Agent": "LOKY/1.0", **headers
        }, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=getattr(self._tls, 'timeout', self.timeout)) as response:
                raw = response.read(8 * 1024 * 1024)
        except urllib.error.HTTPError as exc:
            # Avoid echoing request URLs, query parameters, or authorization headers.
            try:
                detail = exc.read(65536).decode("utf-8", errors="replace")
            except Exception:
                detail = ""
            raise ModelRouterError(f"HTTP {exc.code}: {detail[:500]}", detail=detail) from None
        except Exception as exc:
            raise ModelRouterError(f"تعذر الاتصال بالمزود: {type(exc).__name__}") from None
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise ModelRouterError("استجابة المزود ليست JSON صالحًا.") from None
        if not isinstance(data, dict):
            raise ModelRouterError("صيغة الاستجابة غير متوقعة.")
        return data

    def _rescue_gptoss_tool_call(self, raw_detail: str) -> str | None:
        """إنقاذ رد gpt-oss من جسم خطأ 400 tool_use_failed.

        Groq يرفض استدعاء الأداة الأصلي لأن الطلب بلا tools، لكن failed_generation
        يحمل توليد الموديل الفعلي بصيغة {"name": ..., "arguments": ...} — نحوّله
        لبروتوكول الوكيل النصي {"thought": ..., "tool": ..., "args": ...} أو
        {"final": ...}. يُرجع None لو ما قدرش ينقذ.
        """
        if not raw_detail:
            return None
        try:
            body = json.loads(raw_detail)
            fg = str((body.get("error") or {}).get("failed_generation", "")).strip()
        except Exception:
            return None
        if not fg:
            return None
        obj = None
        try:
            obj = json.loads(fg)
        except Exception:
            start = fg.find("{")
            end = fg.rfind("}")
            if start >= 0 and end > start:
                try:
                    obj = json.loads(fg[start:end + 1])
                except Exception:
                    obj = None
        if not isinstance(obj, dict):
            return None
        name = obj.get("name") or obj.get("tool")
        args = obj.get("arguments") if isinstance(obj.get("arguments"), dict) else obj.get("args")
        if name and isinstance(args, dict):
            return json.dumps({"thought": str(obj.get("thought", "")), "tool": str(name), "args": args},
                              ensure_ascii=False)
        if isinstance(obj.get("final"), str):
            return json.dumps({"final": obj["final"]}, ensure_ascii=False)
        return None

    def _request(self, provider: str, model: str, endpoint: str, key: str,
                 messages: list[dict[str, Any]], temperature: float, max_tokens: int) -> str:
        if provider in ("groq", "openai", "nvidia"):
            payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }
            if provider == "groq" and model.startswith("openai/gpt-oss"):
                # GPT-OSS on Groq uses max_completion_tokens. Its API may otherwise
                # spend the whole generation budget on reasoning and return empty
                # message.content. Ask for a visible answer and keep reasoning out
                # of the user-facing response.
                payload["max_completion_tokens"] = max_tokens
                payload["include_reasoning"] = False
                effort = os.getenv("LOKY_GROQ_REASONING_EFFORT", "low").strip().lower()
                payload["reasoning_effort"] = effort if effort in {"low", "medium", "high"} else "low"
            else:
                payload["max_tokens"] = max_tokens

            if provider == "nvidia":
                # NVIDIA's published Nemotron 3 Ultra cookbook uses the
                # OpenAI-compatible Chat Completions API, top_p=0.95, and
                # chat_template_kwargs.enable_thinking for an explicit OFF switch.
                try:
                    output_limit = int(os.getenv("LOKY_NVIDIA_MAX_OUTPUT_TOKENS", "32768"))
                except ValueError:
                    output_limit = 32768
                output_limit = max(1, min(output_limit, 32768))
                payload["max_tokens"] = min(int(max_tokens), output_limit)
                try:
                    top_p = float(os.getenv("LOKY_NVIDIA_TOP_P", "0.95"))
                except ValueError:
                    top_p = 0.95
                if 0.0 < top_p <= 1.0:
                    payload["top_p"] = top_p
                thinking = os.getenv("LOKY_NVIDIA_ENABLE_THINKING", "on").strip().lower()
                if thinking in {"0", "false", "off", "no", "disabled"}:
                    payload["chat_template_kwargs"] = {"enable_thinking": False}

            url = endpoint.rstrip("/") + "/chat/completions"
            try:
                data = self._post_json(url, payload, {"Authorization": "Bearer " + key})
            except ModelRouterError as exc:
                # gpt-oss مُدرَّب على استدعاء الأدوات: لو وصف النظام أدوات نصيًا (مسار
                # الوكيل/التقييم) فقد يصدر استدعاء أداة بصيغته الأصلية بينما الطلب بلا
                # tools → Groq يرفض بـ 400 tool_use_failed ("Tool choice is none, but
                # model called a tool"). التوجيه النصي لا يمنعه (متحقق منه فعليًا
                # 2026-12-08)، لذلك: ننقذ ردّه الفعلي من failed_generation ونحوّله
                # لبروتوكول الوكيل النصي شفافًا، وإن تعذر ذلك نعيد المحاولة بتعليمة صريحة.
                msg = str(exc)
                if not (provider == "groq" and model.startswith("openai/gpt-oss")
                        and "HTTP 400" in msg and "tool" in msg.lower()):
                    raise
                rescued = self._rescue_gptoss_tool_call(getattr(exc, "detail", "") or "")
                if rescued is not None:
                    data = {"choices": [{"message": {"content": rescued}, "finish_reason": "stop"}]}
                else:
                    patched = [dict(m) if isinstance(m, dict) else m for m in payload.get("messages", [])]
                    for m in patched:
                        if isinstance(m, dict) and m.get("role") == "system":
                            m["content"] = (str(m.get("content", "")) +
                                            "\n\nمهم جدًا: يُمنع نهائيًا استخدام صيغة استدعاء الأدوات الأصلية "
                                            "(native tool/function calls). أجب بنص JSON عادي داخل ردّك النصي "
                                            "وفق تعليمات النظام أعلاه فقط.")
                            break
                    retry_payload = dict(payload)
                    retry_payload["messages"] = patched
                    data = self._post_json(url, retry_payload, {"Authorization": "Bearer " + key})
            choices = data.get("choices")
            if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
                raise ModelRouterError(f"{provider} لم يُرجع أي اختيار صالح. تحقق من استجابة API وسجل الاستخدام.")
            choice = choices[0]
            message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
            content = message.get("content")
            if isinstance(content, list):
                # Accept text-part arrays returned by compatible providers.
                content = "".join(
                    str(part.get("text", "")) for part in content
                    if isinstance(part, dict) and part.get("type", "text") == "text"
                )
            if isinstance(content, str) and content.strip():
                return content.strip()
            refusal = message.get("refusal")
            if isinstance(refusal, str) and refusal.strip():
                return refusal.strip()
            finish_reason = str(choice.get("finish_reason") or "unknown")
            if message.get("tool_calls"):
                raise ModelRouterError(
                    f"{provider} أعاد استدعاء أداة دون نص نهائي؛ مسار المحادثة النصي الحالي لا ينفّذ هذا الاستدعاء."
                )
            if finish_reason == "length":
                raise ModelRouterError(
                    "انتهت ميزانية التوليد قبل إنتاج إجابة ظاهرة. قلّل طول السياق أو ارفع حد التوليد."
                )
            raise ModelRouterError(
                f"{provider} أعاد محتوى نصيًا فارغًا (finish_reason={finish_reason}). "
                "راجع حد التوليد أو سجل المزود أو جرّب طلبًا أقصر."
            )

        if provider == "ollama":
            data = self._post_json(endpoint.rstrip("/") + "/api/chat", {
                "model": model, "messages": messages, "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens},
            }, {})
            return str(data.get("message", {}).get("content") or "")

        if provider == "anthropic":
            system_parts = [str(m.get("content", "")) for m in messages if m.get("role") == "system"]
            conversation = [{"role": "assistant" if m.get("role") == "assistant" else "user",
                             "content": str(m.get("content", ""))}
                            for m in messages if m.get("role") != "system"]
            payload: dict[str, Any] = {"model": model, "max_tokens": max_tokens,
                                       "temperature": temperature, "messages": conversation}
            if system_parts:
                payload["system"] = "\n\n".join(system_parts)
            data = self._post_json(endpoint.rstrip("/") + "/messages", payload, {
                "x-api-key": key, "anthropic-version": "2023-06-01"})
            return "".join(str(x.get("text", "")) for x in data.get("content", []) if x.get("type") == "text")

        if provider == "gemini":
            system_parts = [str(m.get("content", "")) for m in messages if m.get("role") == "system"]
            contents = []
            for m in messages:
                if m.get("role") == "system":
                    continue
                parts: list[dict[str, Any]] = [{"text": str(m.get("content", ""))}]
                for img in (m.get("images") or []):      # صور (base64) لموديلات Gemini متعددة الوسائط
                    if isinstance(img, dict) and img.get("data"):
                        parts.append({"inlineData": {"mimeType": str(img.get("mime") or "image/jpeg"),
                                                     "data": str(img["data"])}})
                contents.append({"role": "model" if m.get("role") == "assistant" else "user", "parts": parts})
            gen = {"temperature": temperature, "maxOutputTokens": max_tokens}
            payload = {"contents": contents, "generationConfig": gen}
            if system_parts:
                payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
            url = (endpoint.rstrip("/") + "/models/" + urllib.parse.quote(model, safe="")
                   + ":generateContent")
            data = self._gemini_call(url, payload, model, key)
            candidates = data.get("candidates", [])
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            return "".join(str(x.get("text", "")) for x in parts if isinstance(x, dict) and not x.get("thought"))

        raise ModelRouterError("المزود غير مدعوم.")

    _THINKING_VARIANTS = ({"thinkingBudget": 0}, {"thinkingLevel": "low"}, None)

    def _gemini_call(self, url: str, payload: dict[str, Any], model: str,
                     api_key: str = "") -> dict[str, Any]:
        """موديلات Gemini الحديثة بتفكّر قبل الرد (ثواني زيادة). للمحادثة نقفل التفكير أو نخفّضه؛
        كل موديل بيقبل صيغة مختلفة، فبنجرّب ونفتكر الصيغة اللي اشتغلت. LOKY_GEMINI_THINKING=default يلغي ده."""
        purpose = getattr(self._tls, "purpose", "chat")
        if os.getenv("LOKY_GEMINI_THINKING", "fast").strip().lower() == "default" or purpose not in ("chat", "memory"):
            return self._post_json(url, payload, {"x-goog-api-key": api_key} if api_key else {})
        known = self._thinking_variant.get(model, "unknown")
        variants = list(self._THINKING_VARIANTS) if known == "unknown" else [known]
        last_error: Exception | None = None
        for variant in variants:
            body = json.loads(json.dumps(payload))
            if variant:
                body["generationConfig"]["thinkingConfig"] = variant
            try:
                data = self._post_json(url, body, {"x-goog-api-key": api_key} if api_key else {})
                self._thinking_variant[model] = variant
                return data
            except ModelRouterError as exc:
                last_error = exc
                # صيغة thinking مش مقبولة => جرّب اللي بعدها؛ أي خطأ تاني (503/429/مفتاح) يطلع زي ما هو
                if "HTTP 400" in str(exc) and variant is not None and known == "unknown":
                    continue
                raise
        raise last_error or ModelRouterError("تعذر الاتصال بـ Gemini.")

    def _safe_error(self, exc: Exception) -> str:
        message = str(exc).replace("\n", " ")[:600]
        env_names = ["GROQ_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
                      "NVIDIA_API_KEY", self.api_key_env]
        for env_name in env_names:
            secret = os.getenv(env_name)
            if secret:
                message = message.replace(secret, "[REDACTED]")
        return message or type(exc).__name__
