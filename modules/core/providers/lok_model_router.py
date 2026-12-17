"""
Gemini is the configured default with local Ollama and Groq fallbacks. Provider
model IDs and capabilities come from the shared provider registry. Secrets are
never written to project JSON.
"""
from __future__ import annotations

import base64
import binascii
import json
import ipaddress
import re
import threading
import time
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterable

from providers.provider_registry import (
    PROVIDER_ALIASES as REGISTERED_PROVIDER_ALIASES,
    PROVIDER_LABELS as REGISTERED_PROVIDER_LABELS,
    PROVIDER_REGISTRY as REGISTERED_PROVIDER_REGISTRY,
    normalize_provider as normalize_registered_provider,
    provider_catalog,
)

from providers.provider_error_policy import (
    ACTION_NEXT_CANDIDATE,
    ACTION_RETRY_SAME_MODEL,
    ACTION_SKIP_PROVIDER,
    CODE_NOT_FOUND,
    CODE_TIMEOUT,
    ProviderRetryPolicy,
    classify_provider_error,
    describe_policy,
)


class ModelRouterError(RuntimeError):
    """Safe, user-facing provider error with secrets removed."""
    def __init__(self, message: str, *, detail: str = ""):
        super().__init__(message)
        # الجسم الخام الكامل للاستجابة (بلا روابط أو مفاتيح) — للمعالجة الداخلية فقط.
        self.detail = detail


class ModelRouter:
    # Compatibility views are derived from the single registry module.
    PROVIDER_REGISTRY = REGISTERED_PROVIDER_REGISTRY
    PROVIDER_LABELS = REGISTERED_PROVIDER_LABELS
    PROVIDER_ALIASES = dict(REGISTERED_PROVIDER_ALIASES)
    DEFAULTS = {
        provider_id: (definition.default_model, definition.default_endpoint)
        for provider_id, definition in PROVIDER_REGISTRY.items()
    }
    KEY_ENVS = {
        provider_id: definition.api_key_env
        for provider_id, definition in PROVIDER_REGISTRY.items()
        if definition.api_key_env
    }
    PROVIDER_ENV_MODELS = {
        provider_id: definition.model_env
        for provider_id, definition in PROVIDER_REGISTRY.items()
    }
    PROVIDER_ENV_ENDPOINTS = {
        provider_id: definition.endpoint_env
        for provider_id, definition in PROVIDER_REGISTRY.items()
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
        self.last_usage: dict[str, Any] | None = None   # توكنات آخر نداء كما أعلنها المزود نفسه
        self._tls = threading.local()      # purpose/timeout لكل خيط (الكمبيوتر والموبايل بيستخدموا نفس الراوتر)
        self._thinking_variant: dict[str, Any] = {}   # أنهي إعداد thinking بيقبله كل موديل Gemini
        self.timings: list[dict[str, Any]] = []        # آخر الطلبات: مين رد وبعد قد إيه (للتشخيص)
        self.retry_policy = ProviderRetryPolicy(delay_overload=float(self.OVERLOAD_RETRY_DELAY))
        self.last_error_codes: list[str] = []   # أكواد أخطاء المزودات في آخر نداء (401/403/429/...)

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
        return normalize_registered_provider(provider)

    @classmethod
    def get_provider_catalog(cls) -> list[dict[str, Any]]:
        """Safe capability metadata for the adapters implemented by this runtime."""
        return provider_catalog()

    @classmethod
    def supports_capability(cls, provider: str, capability: str) -> bool:
        """Read an implemented runtime capability from the shared provider registry."""
        provider_id = cls.normalize_provider(provider)
        provider_capabilities = cls.PROVIDER_REGISTRY[provider_id].capabilities
        if not hasattr(provider_capabilities, capability):
            raise ValueError(f"قدرة غير معروفة في سجل المزودات: {capability}")
        return bool(getattr(provider_capabilities, capability))

    @classmethod
    def providers_for_capability(cls, capability: str) -> list[str]:
        """Return provider IDs whose current VEIO adapter implements a capability."""
        return [
            provider_id
            for provider_id in cls.PROVIDER_REGISTRY
            if cls.supports_capability(provider_id, capability)
        ]

    def configure(self, provider: str, model: str | None = None,
                  endpoint: str | None = None, api_key_env: str | None = None) -> None:
        self.provider = self.normalize_provider(provider)
        default_model, default_endpoint = self.DEFAULTS[self.provider]
        model_env = self.PROVIDER_ENV_MODELS[self.provider]
        endpoint_env = self.PROVIDER_ENV_ENDPOINTS[self.provider]
        # LOKY_CHAT_MODEL remains the backwards-compatible override for Groq.
        legacy_model = os.getenv("LOKY_CHAT_MODEL") if self.provider == "groq" else None
        configured_model = os.getenv(model_env, "").strip()
        # Migrate known legacy Gemini Flash IDs from older local .env files.
        # Never rewrite an unrelated custom model name.
        legacy_gemini_models = {"gemini-2.0-flash", "gemini-2.5-flash"}
        if self.provider == "gemini" and configured_model in legacy_gemini_models:
            configured_model = default_model
            os.environ[model_env] = default_model
        selected_model = str(model or configured_model or legacy_model or default_model).strip()
        if self.provider == "gemini" and selected_model in legacy_gemini_models:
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
                "key_env": self.api_key_env or None}

    def complete(self, messages: list[dict[str, Any]], *, temperature: float = 0.7,
                 max_tokens: int = 2048, purpose: str = "chat",
                 allow_cloud: bool = True, tools: list[dict[str, Any]] | None = None,
                 tool_choice: str | dict[str, Any] | None = None,
                 response_format: dict[str, Any] | None = None) -> str:
        """Run a chat completion and return only the generated text.

        For callers that need visible provider information, use complete_with_info().
        """
        return self.complete_with_info(
            messages, temperature=temperature, max_tokens=max_tokens, purpose=purpose,
            allow_cloud=allow_cloud, tools=tools, tool_choice=tool_choice,
            response_format=response_format,
        )["text"]

    @staticmethod
    def _contains_json_prompt_word(messages: list[dict[str, Any]]) -> bool:
        """DeepSeek JSON mode requires the literal JSON keyword in prompt text."""
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in {"system", "user"}:
                continue
            content = message.get("content")
            if isinstance(content, str) and re.search(r"\bjson\b", content, re.IGNORECASE):
                return True
            if isinstance(content, list):
                for part in content:
                    if (
                        isinstance(part, dict)
                        and isinstance(part.get("text"), str)
                        and re.search(r"\bjson\b", part["text"], re.IGNORECASE)
                    ):
                        return True
        return False

    def complete_with_info(self, messages: list[dict[str, Any]], *, temperature: float = 0.7,
                           max_tokens: int = 2048, purpose: str = "chat",
                           allow_cloud: bool = True, tools: list[dict[str, Any]] | None = None,
                           tool_choice: str | dict[str, Any] | None = None,
                           response_format: dict[str, Any] | None = None,
                           on_delta=None, on_reset=None) -> dict[str, Any]:
        """Complete a request and report the provider actually used.

        A fallback is attempted only if it is explicitly configured (Gemini is the
        agreed Groq fallback) and has the required credential or local endpoint.
        Secrets are never returned in this metadata.

        DeepSeek supports the explicitly requested JSON-object mode through
        `response_format={"type": "json_object"}`. This is JSON mode, not a
        JSON-Schema-constrained response.
        """
        if response_format is not None:
            if type(response_format) is not dict or response_format != {"type": "json_object"}:
                raise ModelRouterError(
                    "DeepSeek JSON mode accepts only response_format={'type':'json_object'}."
                )
            if tools or tool_choice is not None:
                raise ModelRouterError(
                    "DeepSeek JSON-object mode and native tool calls must be requested in separate turns."
                )
            if not self._contains_json_prompt_word(messages):
                raise ModelRouterError(
                    "DeepSeek JSON mode requires the word JSON in a system or user message before the API request."
                )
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
        self.last_error_codes = []   # نداء جديد يعني سجل أكواد جديد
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
        if response_format is not None:
            # Never silently fall back to a provider whose structured-output
            # behavior has not been declared and implemented by this adapter.
            plan = [candidate for candidate in plan if candidate[0] == "deepseek"]
            if not plan:
                raise ModelRouterError(
                    "JSON-object mode is implemented only for a configured DeepSeek model. "
                    "Set LOKY_PROVIDER=deepseek and DEEPSEEK_API_KEY."
                )
        alive = [p for p in plan if (p[0], p[1]) not in self._dead_models]
        plan = alive or plan
        has_images = any(isinstance(m, dict) and m.get("images") for m in messages)
        if has_images and not allow_cloud:
            raise ModelRouterError(
                "وضع الخصوصية الخاص يمنع إرسال الصور للسحابة؛ تحليل الصور محليًا غير مهيأ في موجّه النماذج الحالي."
            )
        if has_images:
            plan = [
                candidate for candidate in plan
                if self.supports_capability(candidate[0], "image_input")
                and not (
                    candidate[0] == "deepseek"
                    and candidate[1] != "deepseek-flash"
                )
            ]
            if not plan:
                image_providers = self.providers_for_capability("image_input")
                supported_labels = "، ".join(
                    self.PROVIDER_LABELS[provider_id] for provider_id in image_providers
                ) or "لا يوجد مزود مهيأ"
                supported_keys = "، ".join(
                    self.PROVIDER_REGISTRY[provider_id].api_key_env
                    for provider_id in image_providers
                    if self.PROVIDER_REGISTRY[provider_id].api_key_env
                )
                raise ModelRouterError(
                    f"فهم الصور غير متاح عبر المزود النشط. مسارات الصور المنفذة حاليًا: "
                    f"{supported_labels}. متغير المفتاح المطلوب: {supported_keys or 'لا يوجد'}."
                    + (" " + " | ".join(errors) if errors else "")
                )
        if not allow_cloud:
            # Even if task routing prefers a cloud provider, discard every cloud endpoint.
            plan = [candidate for candidate in plan if candidate[0] == "ollama"]
            if not plan:
                raise ModelRouterError(
                    "وضع الخصوصية الخاص لا يسمح بمزود سحابي، ولا يوجد مسار Ollama محلي مُعدّ ضمن البدائل."
                )
        stream_enabled = (
            purpose == "chat"
            and callable(on_delta)
            and not tools
            and tool_choice is None
            and response_format is None
            and any(
                self.supports_capability(candidate[0], "streaming")
                and not (candidate[0] == "groq" and candidate[1].startswith("openai/gpt-oss"))
                for candidate in plan
            )
        )
        if not stream_enabled:
            on_delta = None
            on_reset = None

        budget = self._reply_budget()
        if on_delta is None and response_format is None and purpose == "chat" and budget > 0 and plan:
            return self._race(plan, messages, temperature, max_tokens, purpose, primary,
                              errors, attempts, started, budget)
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
            streamed_parts: list[str] = []

            def emit_delta(piece: str) -> None:
                if callable(on_delta) and isinstance(piece, str) and piece:
                    streamed_parts.append(piece)
                    on_delta(piece)

            def reset_partial() -> None:
                if streamed_parts:
                    streamed_parts.clear()
                    if callable(on_reset):
                        on_reset()

            stream_callback = emit_delta if callable(on_delta) else None
            reset_callback = reset_partial if callable(on_delta) else None
            try:
                try:
                    result = self._request_with_options(
                        provider, model, endpoint, key, messages, temperature, max_tokens,
                        tools=tools, tool_choice=tool_choice,
                        enable_native_tools=(purpose == "agent"),
                        response_format=response_format,
                        on_delta=stream_callback, on_reset=reset_callback,
                    )
                except Exception as first_exc:
                    reset_partial()
                    # قرار الإعادة يأتي من السياسة المعلنة (provider_error_policy) لا شرط متفرق:
                    # 503 => إعادة واحدة على نفس الموديل بعد مهلة قابلة للضبط؛ غير ذلك يذهب للقرار الخارجي.
                    first_reason = self._safe_error(first_exc)
                    first_code = classify_provider_error(first_reason)
                    first_action = self.retry_policy.action_for(first_code)
                    if first_action.action == ACTION_RETRY_SAME_MODEL and first_action.max_retries > 0:
                        if first_code not in self.last_error_codes:
                            self.last_error_codes.append(first_code)
                        attempts.append({"provider": provider, "model": model,
                                         "seconds": round(time.monotonic() - t0, 2),
                                         "error": first_reason[:120],
                                         "code": first_code, "policy": first_action.action})
                        time.sleep(first_action.delay_seconds)
                        reset_partial()
                        result = self._request_with_options(
                            provider, model, endpoint, key, messages, temperature, max_tokens,
                            tools=tools, tool_choice=tool_choice,
                            enable_native_tools=(purpose == "agent"),
                            response_format=response_format,
                            on_delta=stream_callback, on_reset=reset_callback,
                        )
                    else:
                        raise
                if not str(result or "").strip():
                    raise ModelRouterError("المزود أرجع استجابة فارغة.")
                took = time.monotonic() - t0
                attempts.append({"provider": provider, "model": model, "seconds": round(took, 2),
                                 "error": "", "code": "", "policy": ""})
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
                    "error_codes": list(self.last_error_codes),
                }
            except Exception as exc:
                reset_partial()
                reason = self._safe_error(exc)
                code = classify_provider_error(reason)
                action = self.retry_policy.action_for(code)
                if code not in self.last_error_codes:
                    self.last_error_codes.append(code)
                attempts.append({"provider": provider, "model": model,
                                 "seconds": round(time.monotonic() - t0, 2), "error": reason[:120],
                                 "code": code, "policy": action.action})
                errors.append(f"{provider}: {reason}")
                if action.mark_dead or ("HTTP 404" in reason and ("no longer available" in reason or "NOT_FOUND" in reason)):
                    self._dead_models.add((provider, model))
                if action.action == ACTION_SKIP_PROVIDER or self._is_provider_auth_error(reason):
                    # Skip subsequent model aliases from this provider, but keep
                    # trying other explicitly configured providers in the plan.
                    auth_failed_providers.add(provider)
                # Continue only through the explicitly configured provider/model order.
                continue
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
                    attempts.append({"provider": provider, "model": model, "seconds": round(took, 2),
                                     "error": "", "code": "", "policy": ""})
                    if winner is None:
                        winner = (cand, text)
                else:
                    race_code = classify_provider_error(err)
                    race_action = self.retry_policy.action_for(race_code)
                    if race_code not in self.last_error_codes:
                        self.last_error_codes.append(race_code)
                    attempts.append({"provider": provider, "model": model, "seconds": round(took, 2),
                                     "error": err[:120], "code": race_code, "policy": race_action.action})
                    errors.append(f"{provider}: {err}")
                    if race_action.action == ACTION_SKIP_PROVIDER or self._is_provider_auth_error(err):
                        auth_failed_providers.add(provider)
                    if race_action.mark_dead or ("HTTP 404" in err and ("no longer available" in err or "NOT_FOUND" in err)):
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
                    "primary_provider": primary, "seconds": round(total, 2),
                    "error_codes": list(self.last_error_codes)}
        for cand, t_start in pending.values():          # لسه شغّالين لما الميزانية خلصت
            if CODE_TIMEOUT not in self.last_error_codes:
                self.last_error_codes.append(CODE_TIMEOUT)
            attempts.append({"provider": cand[0], "model": cand[1],
                             "seconds": round(time.monotonic() - t_start, 2),
                             "error": "TimeoutError: تعدّى ميزانية الرد",
                             "code": CODE_TIMEOUT, "policy": ACTION_NEXT_CANDIDATE})
            errors.append(f"{cand[0]}: تعدّى ميزانية الرد ({hard:g}ث)")
        self._record_timing(purpose, attempts, total, ok=False)
        raise ModelRouterError(self._friendly_failure(errors, attempts, hard))
    OVERLOAD_RETRY_DELAY = 1.5
    _dead_models: set = set()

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

    def last_call_summary(self) -> dict[str, Any]:
        """ملخص آخر نداء جاهز للواجهة: المزود والنموذج الفعليين وزمن كل محاولة.

        بلا أسرار — أسماء المزودات والنماذج والأزمنة فقط، ورسائل الخطأ
        مقصوصة كما في التوقيتات المحفوظة.
        """
        last = self.timings[-1] if self.timings else None
        attempts_view = [
            {"provider": a.get("provider"), "model": a.get("model"),
             "seconds": a.get("seconds"), "error": a.get("error") or "",
             "code": a.get("code") or "", "policy": a.get("policy") or ""}
            for a in (last.get("attempts") or [])
        ] if last else []
        codes = [a["code"] for a in attempts_view if a.get("code")]
        return {
            "provider": self.last_used_provider,
            "model": self.last_used_model,
            "fallback_used": self.last_fallback_used,
            "ok": bool(last and last.get("ok")),
            "total_seconds": float(last.get("total", 0.0)) if last else None,
            "usage": dict(self.last_usage) if self.last_usage else None,
            "attempts": attempts_view,
            "error_codes": codes,
        }

    _PRICE_FILE_DEFAULT = Path(__file__).resolve().parents[3] / "data" / "catalogs" / "MODEL_PRICES_AR.json"
    _COST_NOTE = ("أسعار مرجعية بالدولار لكل مليون توكن من ملف الأسعار؛ تقديرية وقابلة للتغير "
                  "— أي مزود أو نموذج بلا سعر مسجَّل لا يُدَّعى له حساب تكلفة.")

    @classmethod
    def _load_price_table(cls) -> dict[str, Any]:
        path_value = os.getenv("LOKY_MODEL_PRICES", "").strip()
        path = Path(path_value) if path_value else cls._PRICE_FILE_DEFAULT
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        prices = loaded.get("prices") if isinstance(loaded, dict) else None
        return prices if isinstance(prices, dict) else {}

    def _record_usage(self, provider: str, model: str, data: Any) -> None:
        """تسجيل توكنات آخر نداء كما أعلنها المزود — بلا تخمين ولا حساب تقريبي."""
        usage: dict[str, int] = {}
        if isinstance(data, dict):
            raw = data.get("usage")
            if isinstance(raw, dict):
                if isinstance(raw.get("prompt_tokens"), int) and isinstance(raw.get("completion_tokens"), int):
                    usage = {"input_tokens": raw["prompt_tokens"], "output_tokens": raw["completion_tokens"]}
                elif isinstance(raw.get("input_tokens"), int) and isinstance(raw.get("output_tokens"), int):
                    usage = {"input_tokens": raw["input_tokens"], "output_tokens": raw["output_tokens"]}
            if not usage and (isinstance(data.get("prompt_eval_count"), int)
                              or isinstance(data.get("eval_count"), int)):
                usage = {"input_tokens": int(data.get("prompt_eval_count") or 0),
                         "output_tokens": int(data.get("eval_count") or 0)}
            meta = data.get("usageMetadata")
            if not usage and isinstance(meta, dict) and isinstance(meta.get("promptTokenCount"), int):
                usage = {"input_tokens": meta["promptTokenCount"],
                         "output_tokens": int(meta.get("candidatesTokenCount") or 0)}
        self.last_usage = {"provider": provider, "model": model, **usage} if usage else None

    def estimate_last_cost(self) -> dict[str, Any]:
        """تقدير تكلفة آخر نداء — فقط حين يتوفر استخدام مُعلن وسعر مرجعي مسجَّل.

        بلا أسعار أو بلا استخدام: حالة صادقة تمنع الادعاء — لا رقم تكلفة مخترع.
        """
        usage = self.last_usage
        if not usage or ("input_tokens" not in usage and "output_tokens" not in usage):
            return {"status": "no_usage", "note": "المزود لم يعلن استخدام توكنات في آخر نداء — لا تقدير تكلفة."}
        if usage["provider"] == "ollama":
            return {"status": "ok", "cost_usd": 0.0, "approximate": False,
                    "note": "نموذج محلي: لا تكلفة API.", "usage": dict(usage)}
        prices = self._load_price_table()
        provider_prices = prices.get(usage["provider"])
        entry = None
        if isinstance(provider_prices, dict):
            entry = provider_prices.get(usage["model"]) or provider_prices.get("*")
        if not isinstance(entry, dict) or not isinstance(entry.get("input"), (int, float)) \
                or not isinstance(entry.get("output"), (int, float)):
            return {"status": "no_price",
                    "note": "لا سعر مرجعي مسجَّل لهذا المزود/النموذج في ملف الأسعار — لا تقدير تكلفة. "
                            + self._COST_NOTE,
                    "usage": dict(usage)}
        cost = (usage.get("input_tokens", 0) / 1e6 * float(entry["input"])
                + usage.get("output_tokens", 0) / 1e6 * float(entry["output"]))
        return {"status": "ok", "cost_usd": round(cost, 6), "approximate": True,
                "note": self._COST_NOTE, "usage": dict(usage)}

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

    def retry_policy_report(self) -> str:
        """تقرير عربي مقروء بسياسة إعادة المحاولة الحالية لكل كود مزود."""
        return describe_policy(self.retry_policy)

    def _model_for(self, provider: str) -> str:
        env_name = self.PROVIDER_ENV_MODELS[provider]
        return os.getenv(env_name, "").strip() or self.DEFAULTS[provider][0]

    def _endpoint_for(self, provider: str) -> str:
        env_name = self.PROVIDER_ENV_ENDPOINTS[provider]
        return os.getenv(env_name, "").strip().rstrip("/") or self.DEFAULTS[provider][1]

    def _post_sse(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        on_event,
        *,
        require_done: bool = True,
    ) -> int:
        """Read a bounded server-sent-event response without buffering the whole body."""
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
                "Cache-Control": "no-cache",
                "User-Agent": "VEIO/1.0",
                **headers,
            },
            method="POST",
        )
        try:
            response = urllib.request.urlopen(
                request,
                timeout=getattr(self._tls, "timeout", self.timeout),
            )
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read(65536).decode("utf-8", errors="replace")
            except Exception:
                detail = ""
            raise ModelRouterError(
                f"HTTP {exc.code}: {detail[:500]}",
                detail=detail,
            ) from None
        except Exception as exc:
            raise ModelRouterError(
                f"تعذر الاتصال ببث المزود: {type(exc).__name__}"
            ) from None

        total_bytes = 0
        event_count = 0
        saw_done = False
        data_lines: list[str] = []

        def dispatch() -> None:
            nonlocal event_count, saw_done, data_lines
            if not data_lines:
                return
            raw_data = "\n".join(data_lines)
            data_lines = []
            if raw_data.strip() == "[DONE]":
                saw_done = True
                return
            try:
                event = json.loads(raw_data)
            except ValueError:
                raise ModelRouterError("وصل حدث SSE غير صالح من مزود النموذج.") from None
            if not isinstance(event, dict):
                raise ModelRouterError("صيغة حدث SSE من مزود النموذج غير متوقعة.")
            if isinstance(event.get("error"), dict):
                error_data = event["error"]
                message = str(error_data.get("message") or error_data.get("status") or "stream error")
                raise ModelRouterError("خطأ أثناء بث المزود: " + message[:300])
            event_count += 1
            on_event(event)

        try:
            with response:
                while True:
                    raw_line = response.readline(65_537)
                    if not raw_line:
                        break
                    total_bytes += len(raw_line)
                    if len(raw_line) > 65_536:
                        raise ModelRouterError("حدث SSE تجاوز الحد المسموح لطول السطر.")
                    if total_bytes > 16 * 1024 * 1024:
                        raise ModelRouterError("بث النموذج تجاوز حد النقل الآمن (16 MiB).")
                    line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
                    if not line:
                        dispatch()
                        if saw_done:
                            break
                        continue
                    if line.startswith(":"):
                        continue
                    if line.startswith("data:"):
                        value = line[5:]
                        if value.startswith(" "):
                            value = value[1:]
                        data_lines.append(value)
                if data_lines:
                    dispatch()
        except ModelRouterError:
            raise
        except Exception as exc:
            raise ModelRouterError(
                f"انقطع بث المزود: {type(exc).__name__}"
            ) from None

        if require_done and not saw_done:
            raise ModelRouterError("انقطع بث المزود قبل علامة اكتمال الرد.")
        if event_count == 0:
            raise ModelRouterError("لم يصل أي محتوى صالح من بث المزود.")
        return event_count

    def _stream_openai_compatible(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        on_delta,
    ) -> str:
        """Stream visible text deltas; reasoning and native tool calls stay hidden/unsupported."""
        streamed: list[str] = []
        stream_payload = dict(payload)
        stream_payload["stream"] = True

        def consume(event: dict[str, Any]) -> None:
            choices = event.get("choices")
            if not isinstance(choices, list):
                return
            for choice in choices:
                if not isinstance(choice, dict):
                    continue
                delta = choice.get("delta")
                if not isinstance(delta, dict):
                    continue
                if (
                    delta.get("tool_calls")
                    or delta.get("function_call")
                    or choice.get("finish_reason") in ("tool_calls", "function_call")
                ):
                    raise ModelRouterError(
                        "الموديل بدأ استدعاء أداة أثناء البث، لكن مسار الأدوات الأصلي غير مفعّل هنا."
                    )
                content = delta.get("content")
                if isinstance(content, list):
                    content = "".join(
                        str(part.get("text", ""))
                        for part in content
                        if isinstance(part, dict) and part.get("type", "text") == "text"
                    )
                if not isinstance(content, str) or not content:
                    # Deliberately ignore reasoning_content and other hidden fields.
                    content = delta.get("refusal")
                    if not isinstance(content, str) or not content:
                        continue
                streamed.append(content)
                on_delta(content)

        self._post_sse(url, stream_payload, headers, consume, require_done=True)
        text = "".join(streamed).strip()
        if not text:
            raise ModelRouterError("اكتمل البث دون نص ظاهر للمستخدم.")
        return text

    def _stream_gemini(
        self,
        url: str,
        payload: dict[str, Any],
        model: str,
        api_key: str,
        on_delta,
        on_reset=None,
    ) -> str:
        """Gemini streamGenerateContent SSE adapter with its existing thinking variants."""
        stream_url = url.replace(":generateContent", ":streamGenerateContent")
        stream_url += "&alt=sse" if "?" in stream_url else "?alt=sse"
        purpose = getattr(self._tls, "purpose", "chat")
        known = self._thinking_variant.get(model, "unknown")
        thinking_mode = os.getenv("LOKY_GEMINI_THINKING", "fast").strip().lower()
        variants = (
            list(self._THINKING_VARIANTS)
            if known == "unknown" and purpose in ("chat", "memory") and thinking_mode != "default"
            else [known if known != "unknown" else None]
        )
        last_error: Exception | None = None

        for variant in variants:
            body = json.loads(json.dumps(payload))
            if variant:
                body["generationConfig"]["thinkingConfig"] = variant
            streamed: list[str] = []
            saw_finish = False

            def consume(event: dict[str, Any]) -> None:
                nonlocal saw_finish
                candidates = event.get("candidates")
                if not isinstance(candidates, list):
                    return
                for candidate in candidates:
                    if not isinstance(candidate, dict):
                        continue
                    if candidate.get("finishReason"):
                        saw_finish = True
                    content = candidate.get("content")
                    parts = content.get("parts", []) if isinstance(content, dict) else []
                    if any(
                        isinstance(part, dict)
                        and (part.get("functionCall") or part.get("function_call"))
                        for part in parts
                    ):
                        raise ModelRouterError(
                            "Gemini أعاد استدعاء دالة أثناء البث؛ تنفيذ الأدوات الأصلية غير مفعّل في هذا المسار."
                        )
                    for part in parts:
                        if not isinstance(part, dict) or part.get("thought"):
                            continue
                        delta = part.get("text")
                        if isinstance(delta, str) and delta:
                            streamed.append(delta)
                            on_delta(delta)

            try:
                self._post_sse(
                    stream_url,
                    body,
                    {"x-goog-api-key": api_key} if api_key else {},
                    consume,
                    require_done=False,
                )
                if not streamed or not saw_finish:
                    raise ModelRouterError("انتهى بث Gemini قبل وصول إجابة مكتملة.")
                self._thinking_variant[model] = variant
                return "".join(streamed).strip()
            except ModelRouterError as exc:
                last_error = exc
                if streamed and callable(on_reset):
                    on_reset()
                # Retry only the known-compatible thinking variants, and only for a
                # request-shape HTTP 400 before a successful stream.
                if (
                    "HTTP 400" in str(exc)
                    and variant is not None
                    and known == "unknown"
                ):
                    continue
                raise
        raise last_error or ModelRouterError("تعذر إكمال بث Gemini.")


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

    def _request_with_options(
        self, provider: str, model: str, endpoint: str, key: str,
        messages: list[dict[str, Any]], temperature: float, max_tokens: int,
        *, tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
        enable_native_tools: bool = False,
        response_format: dict[str, Any] | None = None,
        on_delta=None,
        on_reset=None,
    ) -> str:
        """Pass provider-specific request options without changing adapter signatures."""
        previous_tools = getattr(self._tls, "deepseek_tools", None)
        previous_choice = getattr(self._tls, "deepseek_tool_choice", None)
        previous_response_format = getattr(self._tls, "deepseek_response_format", None)
        active = provider == "deepseek" and enable_native_tools and bool(tools)
        if active:
            self._tls.deepseek_tools = tools
            self._tls.deepseek_tool_choice = tool_choice or "auto"
        else:
            self._tls.deepseek_tools = None
            self._tls.deepseek_tool_choice = None
        self._tls.deepseek_response_format = (
            dict(response_format)
            if provider == "deepseek" and response_format is not None
            else None
        )
        try:
            if callable(on_delta):
                return self._request(
                    provider, model, endpoint, key, messages, temperature, max_tokens,
                    on_delta=on_delta, on_reset=on_reset,
                )
            return self._request(
                provider, model, endpoint, key, messages, temperature, max_tokens
            )
        finally:
            self._tls.deepseek_tools = previous_tools
            self._tls.deepseek_tool_choice = previous_choice
            self._tls.deepseek_response_format = previous_response_format

    @staticmethod
    def _detect_deepseek_image_mime(data: bytes) -> str | None:
        """Detect the real image type from its file signature, not caller MIME."""
        if data.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if data.startswith((b"GIF87a", b"GIF89a")):
            return "image/gif"
        if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return "image/webp"
        return None

    @staticmethod
    def _deepseek_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Translate VEIO's internal image attachments into DeepSeek's OpenAI format."""
        converted: list[dict[str, Any]] = []
        total_inline_chars = 0
        image_count = 0
        allowed_mimes = {"image/jpeg", "image/png", "image/gif", "image/webp"}
        for raw in messages:
            if not isinstance(raw, dict):
                converted.append(raw)
                continue
            message = dict(raw)
            images = message.pop("images", None) or []
            if not images:
                converted.append(message)
                continue
            if message.get("role") != "user":
                raise ModelRouterError(
                    "DeepSeek يقبل مرفقات الصور في رسالة المستخدم فقط."
                )
            original = message.get("content", "")
            if isinstance(original, list):
                parts = list(original)
            else:
                parts = [{"type": "text", "text": str(original or "")}]
            for image in images:
                image_count += 1
                if image_count > 600:
                    raise ModelRouterError("DeepSeek يسمح بحد أقصى 600 صورة في الطلب الواحد.")
                if not isinstance(image, dict):
                    raise ModelRouterError("صيغة مرفق صورة DeepSeek غير صالحة.")
                url = str(image.get("url", "") or "").strip()
                data = str(image.get("data", "") or "").strip()
                mime = str(image.get("mime", "") or "image/jpeg").strip().lower()
                if data.startswith("data:"):
                    header, separator, encoded = data.partition(",")
                    if not separator or ";base64" not in header.lower():
                        raise ModelRouterError("مرفق الصورة يجب أن يكون Base64 صالحًا.")
                    header_mime = header[5:].split(";", 1)[0].strip().lower()
                    mime = header_mime or mime
                    data = encoded
                if url:
                    try:
                        parsed = urllib.parse.urlsplit(url)
                        host = (parsed.hostname or "").lower().rstrip(".")
                        private_host = host in {"localhost", "metadata.google.internal"} or (
                            host.endswith((".localhost", ".local", ".internal"))
                        )
                        try:
                            address = ipaddress.ip_address(host)
                            private_host = private_host or not address.is_global
                        except ValueError:
                            pass
                    except ValueError:
                        parsed, host, private_host = None, "", True
                    if (
                        parsed is None or parsed.scheme.lower() != "https"
                        or not host or parsed.username is not None or parsed.password is not None
                        or private_host or len(url) > 8192
                    ):
                        raise ModelRouterError("رابط صورة DeepSeek يجب أن يكون HTTPS عامًا وصالحًا.")
                    image_url = url
                elif data:
                    if mime == "image/jpg":
                        mime = "image/jpeg"
                    if len(data) > 44 * 1024 * 1024:
                        raise ModelRouterError("حجم الصورة يتجاوز حد DeepSeek للصور المضمنة.")
                    try:
                        decoded_image = base64.b64decode(data, validate=True)
                    except (binascii.Error, ValueError):
                        raise ModelRouterError("بيانات الصورة Base64 غير صالحة.") from None
                    if len(decoded_image) > 32 * 1024 * 1024:
                        raise ModelRouterError("حجم الصورة المفكوك يتجاوز حد 32 MiB لكل صورة.")
                    detected_mime = ModelRouter._detect_deepseek_image_mime(decoded_image)
                    if detected_mime not in allowed_mimes:
                        raise ModelRouterError(
                            "محتوى الصورة لا يطابق صيغة صور مدعومة فعلًا (JPEG/PNG/GIF/WebP)."
                        )
                    mime = detected_mime
                    total_inline_chars += len(data)
                    if total_inline_chars > 44 * 1024 * 1024:
                        raise ModelRouterError("إجمالي الصور يتجاوز حد DeepSeek للطلب الواحد.")
                    image_url = f"data:{mime};base64,{data}"
                else:
                    raise ModelRouterError("مرفق صورة DeepSeek لا يحتوي بيانات أو رابطًا.")
                parts.append({"type": "image_url", "image_url": {"url": image_url}})
            message["content"] = parts
            converted.append(message)
        encoded_request = json.dumps(converted, ensure_ascii=False).encode("utf-8")
        if len(encoded_request) > 47 * 1024 * 1024:
            raise ModelRouterError(
                "حجم طلب النص والصور يتجاوز الحد المحلي 47 MiB؛ احذف بعض الصور أو قلّل حجم المرفقات."
            )
        return converted

    @staticmethod
    def _deepseek_tool_call_text(message: dict[str, Any]) -> str:
        """Convert validated protocol shape to ToolAgent's existing JSON envelope."""
        raw_calls = message.get("tool_calls")
        if not isinstance(raw_calls, list) or not raw_calls:
            raise ModelRouterError("DeepSeek أعاد قائمة استدعاءات أدوات غير صالحة.")
        calls = []
        for raw in raw_calls:
            if not isinstance(raw, dict):
                raise ModelRouterError("DeepSeek أعاد استدعاء أداة غير صالح.")
            function = raw.get("function")
            if not isinstance(function, dict):
                raise ModelRouterError("DeepSeek أعاد تعريف أداة غير صالح.")
            name = str(function.get("name", "") or "").strip()
            try:
                arguments = json.loads(str(function.get("arguments", "{}") or "{}"))
            except (TypeError, ValueError):
                raise ModelRouterError("DeepSeek أعاد مدخلات أداة ليست JSON صالحًا.") from None
            if not name or not isinstance(arguments, dict):
                raise ModelRouterError("DeepSeek أعاد اسم أداة أو مدخلات غير صالحة.")
            calls.append({"tool": name, "args": arguments})
            if len(calls) > 20:
                raise ModelRouterError("DeepSeek أعاد عددًا أكبر من الحد المسموح لاستدعاءات الأدوات.")
        return json.dumps({"tools": calls}, ensure_ascii=False, separators=(",", ":"))

    def _request(self, provider: str, model: str, endpoint: str, key: str,
                 messages: list[dict[str, Any]], temperature: float, max_tokens: int,
                 on_delta=None, on_reset=None) -> str:
        if provider in ("groq", "openai", "nvidia", "deepseek", "mistral", "qwen"):
            request_messages = (
                self._deepseek_messages(messages)
                if provider == "deepseek" else messages
            )
            is_gpt_63_astra = provider == "openai" and model == "gpt-6.3-astra"
            payload: dict[str, Any] = {
                "model": model,
                "messages": request_messages,
            }
            if not is_gpt_63_astra:
                payload["temperature"] = temperature
            if is_gpt_63_astra:
                # GPT-6.3 Astra rejects custom temperature/top_p and requires a
                # positive reasoning effort. Chat Completions supports text and
                # streaming, but native tool calling remains Responses-only.
                effort = os.getenv("LOKY_OPENAI_REASONING_EFFORT", "medium").strip().lower()
                payload["reasoning_effort"] = (
                    effort if effort in {"low", "medium", "high", "xhigh", "max"} else "medium"
                )
            if provider == "deepseek":
                json_response_format = getattr(self._tls, "deepseek_response_format", None)
                if json_response_format is not None:
                    payload["response_format"] = dict(json_response_format)
                native_tools = getattr(self._tls, "deepseek_tools", None)
                if native_tools:
                    payload["tools"] = native_tools
                    payload["tool_choice"] = (
                        getattr(self._tls, "deepseek_tool_choice", None) or "auto"
                    )
                    # VEIO validates and executes every returned function call itself.
                    # Non-thinking mode keeps the Chat Completions tool-choice contract clear.
                    payload["thinking"] = {"type": "disabled"}
            if is_gpt_63_astra:
                payload["max_completion_tokens"] = max_tokens
            elif provider == "groq" and model.startswith("openai/gpt-oss"):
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
            if (
                callable(on_delta)
                and self.supports_capability(provider, "streaming")
                and not (provider == "groq" and model.startswith("openai/gpt-oss"))
                and not (provider == "deepseek" and getattr(self._tls, "deepseek_tools", None))
            ):
                return self._stream_openai_compatible(
                    url, payload, {"Authorization": "Bearer " + key}, on_delta
                )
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
            self._record_usage(provider, model, data)
            choices = data.get("choices")
            if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
                raise ModelRouterError(f"{provider} لم يُرجع أي اختيار صالح. تحقق من استجابة API وسجل الاستخدام.")
            choice = choices[0]
            message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
            json_object_mode = (
                provider == "deepseek"
                and bool(getattr(self._tls, "deepseek_response_format", None))
            )
            if provider == "deepseek" and message.get("tool_calls"):
                if json_object_mode:
                    raise ModelRouterError(
                        "DeepSeek JSON Output unexpectedly returned tool calls instead of a JSON object."
                    )
                return self._deepseek_tool_call_text(message)
            content = message.get("content")
            if isinstance(content, list):
                # Accept text-part arrays returned by compatible providers.
                content = "".join(
                    str(part.get("text", "")) for part in content
                    if isinstance(part, dict) and part.get("type", "text") == "text"
                )
            if json_object_mode:
                if not isinstance(content, str) or not content.strip():
                    finish_reason = str(choice.get("finish_reason") or "unknown")
                    detail = (
                        "output was truncated by the token limit"
                        if finish_reason == "length"
                        else "the provider returned no JSON content"
                    )
                    raise ModelRouterError(
                        f"DeepSeek JSON Output returned empty content ({detail}). "
                        "Include the word JSON in the prompt and allow enough output tokens."
                    )
                try:
                    parsed_json = json.loads(content.strip())
                except (TypeError, ValueError):
                    raise ModelRouterError(
                        "DeepSeek JSON Output returned invalid JSON. Include the word JSON in the prompt and allow enough output tokens."
                    ) from None
                if type(parsed_json) is not dict:
                    raise ModelRouterError(
                        "DeepSeek JSON Output must return a top-level JSON object."
                    )
                return json.dumps(parsed_json, ensure_ascii=False, separators=(",", ":"))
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
            self._record_usage(provider, model, data)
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
            self._record_usage(provider, model, data)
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
            if callable(on_delta) and self.supports_capability(provider, "streaming"):
                return self._stream_gemini(url, payload, model, key, on_delta, on_reset=on_reset)
            data = self._gemini_call(url, payload, model, key)
            self._record_usage(provider, model, data)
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
        env_names = [
            "GROQ_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
            "NVIDIA_API_KEY", "DEEPSEEK_API_KEY", "MISTRAL_API_KEY", "DASHSCOPE_API_KEY",
            self.api_key_env,
        ]
        for env_name in env_names:
            secret = os.getenv(env_name)
            if secret:
                message = message.replace(secret, "[REDACTED]")
        return message or type(exc).__name__
