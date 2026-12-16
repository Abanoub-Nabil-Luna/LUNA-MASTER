# -*- coding: utf-8 -*-
"""سجل القدرات على مستوى كل نموذج — بيانات معلنة + بوابة تحقق فعلي قبل الإعلان.

سجل `provider_registry` يصف قدرات Adapter VEIO على مستوى المزود. هذا الملف
يضيف الطبقة الناقصة: لكل نموذج افتراضي سطر بيانات معلنة (context window،
حدود الإخراج، التكلفة، حدود الاستخدام) مع حالة تحقق منفصلة.

القاعدة الحاكمة: **لا يُعلن أي رقم قدرة كحقيقة قبل تحقق فعلي.** الأرقام
المعلنة في `MODEL_SPECS` تبقى "claims" حتى ينجح `probe_model()` بنداء حقيقي
للمزود، وحينها فقط تُصبح `verified_capabilities()` تُظهر الأرقام المُتحقق
منها. لا مفاتيح API تُكتب في سجل التحقق ولا في الدليل.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from modules.core.providers.provider_registry import PROVIDER_REGISTRY
from modules.foundation.secrets import scrub_text

# بذرة الكتالوج: النماذج الافتراضية لكل مزود. الحقول المجهولة تبقى None
# بصدق حتى يتحقق منها probe_model أو يحدّثها المالك من مرجع رسمي.
MODEL_SPECS: dict[tuple[str, str], dict[str, Any]] = {}


def _seed_default_specs() -> None:
    for provider_id, definition in PROVIDER_REGISTRY.items():
        MODEL_SPECS[(provider_id, definition.default_model)] = {
            "provider_id": provider_id,
            "model_id": definition.default_model,
            "context_window_tokens": None,
            "max_output_tokens": None,
            "cost_usd_per_mtok_input": None,
            "cost_usd_per_mtok_output": None,
            "rate_limit_note": "",
            "image_input": bool(definition.capabilities.image_input),
            "source": "",
        }


_seed_default_specs()

# Current public DeepSeek model IDs and advertised limits from GET /models.
MODEL_SPECS[("deepseek", "deepseek-flash")].update({
    "context_window_tokens": 1_048_576,
    "max_output_tokens": 393_216,
    "rate_limit_note": "تختلف الأسعار حسب cache hit وساعات الذروة؛ افحص صفحة الأسعار الرسمية.",
    "source": "https://api-docs.deepseek.com/api/list-models/",
})
MODEL_SPECS[("deepseek", "deepseek-v4-pro")] = {
    "provider_id": "deepseek",
    "model_id": "deepseek-v4-pro",
    "context_window_tokens": 1_048_576,
    "max_output_tokens": 393_216,
    "cost_usd_per_mtok_input": None,
    "cost_usd_per_mtok_output": None,
    "rate_limit_note": "تختلف الأسعار حسب النموذج وcache hit وساعات الذروة؛ افحص صفحة الأسعار الرسمية.",
    "image_input": False,
    "source": "https://api-docs.deepseek.com/api/list-models/",
}


@dataclass(frozen=True)
class ModelVerificationStore:
    """سجل تحقق دائم على القرص — يُحدَّث فقط من probe_model أو قرار موثق."""

    path: Path

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"schema_version": 1, "records": {}}
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            return {"schema_version": 1, "records": {}}
        return data

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(
            prefix=".model-verification-", suffix=".tmp", dir=str(self.path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(data, ensure_ascii=False, indent=2))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except OSError:
            try:
                Path(temporary).unlink(missing_ok=True)
            except OSError:
                pass
            raise

    @staticmethod
    def _key(provider_id: str, model_id: str) -> str:
        return f"{provider_id}::{model_id}"

    def get(self, provider_id: str, model_id: str) -> dict | None:
        record = self._read()["records"].get(self._key(provider_id, model_id))
        return dict(record) if isinstance(record, dict) else None

    def record(
        self,
        provider_id: str,
        model_id: str,
        *,
        verified: bool,
        method: str,
        evidence: str,
        checks: dict[str, Any] | None = None,
    ) -> dict:
        now = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        record = {
            "provider_id": str(provider_id),
            "model_id": str(model_id),
            "verified": bool(verified),
            "checked_at": now,
            "method": str(method),
            "evidence": str(evidence)[:500],
            "checks": dict(checks or {}),
        }
        data = self._read()
        data["records"][self._key(provider_id, model_id)] = record
        self._write(data)
        return dict(record)


def default_verification_store() -> ModelVerificationStore:
    """موقع السجل: متغير بيئة اختياري، وإلا lok_data داخل المستودع."""
    configured = os.getenv("LOKY_MODEL_VERIFICATION_PATH", "").strip()
    if configured:
        return ModelVerificationStore(Path(configured).expanduser())
    base = Path(__file__).resolve().parents[3]
    return ModelVerificationStore(base / "lok_data" / "model_capability_verification.json")


def _http_get_json(url: str, headers: dict, timeout: float = 10.0) -> dict:
    request = urllib.request.Request(url, headers={**headers, "Accept": "application/json"}, method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


class _RejectDeepSeekRedirects(urllib.request.HTTPRedirectHandler):
    """Never follow redirects while sending a DeepSeek account credential."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            "DeepSeek account endpoint redirects are disabled to protect the API key.",
            headers,
            fp,
        )


def _http_get_json_no_redirect(url: str, headers: dict, timeout: float = 10.0) -> dict:
    """GET JSON without following HTTP redirects or forwarding Authorization."""
    request = urllib.request.Request(url, headers={**headers, "Accept": "application/json"}, method="GET")
    opener = urllib.request.build_opener(_RejectDeepSeekRedirects())
    with opener.open(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _strip_key(value: Any, secrets: list[str] | None = None) -> str:
    text = scrub_text(str(value or ""))
    for secret in secrets or []:
        if secret:
            text = text.replace(secret, "[redacted]")
    return text[:300]


def _safe_model_metadata(row: dict[str, Any]) -> dict[str, Any]:
    """Keep only documented, bounded model-list metadata; ignore unknown fields."""
    result: dict[str, Any] = {}
    model_id = str(row.get("id", "")).strip()
    name = str(row.get("name", "")).strip()
    if model_id:
        result["id"] = model_id[:160]
    if name:
        result["name"] = name[:160]
    for source, target in (
        ("context_window", "context_window_tokens"),
        ("max_output_tokens", "max_output_tokens"),
    ):
        value = row.get(source)
        if type(value) is int and 0 < value <= 100_000_000:
            result[target] = value
    for source in ("input_modalities", "output_modalities"):
        values = row.get(source)
        if isinstance(values, list):
            result[source] = sorted({
                str(value).strip().lower()
                for value in values
                if str(value).strip().lower() in {"text", "image", "audio", "video"}
            })[:8]
    effort = row.get("effort")
    if isinstance(effort, dict):
        levels = effort.get("supported_levels")
        if isinstance(levels, list):
            result["supported_effort_levels"] = [
                str(level).strip().lower()[:24]
                for level in levels[:12]
                if str(level).strip()
            ]
        default_level = effort.get("default_level")
        if isinstance(default_level, str) and default_level.strip():
            result["default_effort_level"] = default_level.strip().lower()[:24]
    api_capabilities = row.get("api_capabilities")
    if isinstance(api_capabilities, dict):
        result["api_capability_protocols"] = sorted(
            str(key)[:80] for key in api_capabilities
            if isinstance(key, str) and key.strip()
        )[:20]
    return result


def probe_model(
    provider_id: str,
    model_id: str,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: float = 10.0,
    transport: Callable[[str, dict], dict] | None = None,
    store: ModelVerificationStore | None = None,
) -> dict:
    """تحقق فعلي بنداء حقيقي للمزود — يسجل الدليل قبل الإعلان بأي قدرة.

    - gemini: models.get يُرجع inputTokenLimit → حد سياق مُتحقق منه.
    - ollama: /api/tags للتأكد من وجود النموذج محليًا (بلا أرقام).
    - openai-compatible و anthropic: قائمة الموديلات للتأكد من وجود الموديل.
    الفشل يُسجَّل بصدق verified=False، ولا يُرفع أي رقم لم يُرجعه المزود.
    """
    provider_id = str(provider_id or "").strip()
    model_id = str(model_id or "").strip()
    definition = PROVIDER_REGISTRY.get(provider_id)
    if definition is None:
        raise ValueError(f"مزود غير مدعوم: {provider_id}")
    store = store or default_verification_store()
    fetch = transport or _http_get_json
    headers: dict[str, str] = {}
    url = ""
    protocol = definition.protocol

    if protocol == "google-generate-content":
        if not api_key:
            raise RuntimeError("probe_model يحتاج مفتاح GEMINI_API_KEY للتحقق الفعلي.")
        base = (base_url or definition.default_endpoint).rstrip("/")
        url = f"{base}/models/{model_id}"
        headers = {"x-goog-api-key": api_key}
    elif protocol == "ollama-chat":
        base = (base_url or definition.default_endpoint).rstrip("/")
        url = f"{base}/api/tags"
    elif protocol == "openai-compatible-chat":
        if not api_key:
            raise RuntimeError(f"probe_model يحتاج مفتاح {definition.api_key_env} للتحقق الفعلي.")
        base = (base_url or definition.default_endpoint).rstrip("/")
        url = f"{base}/models"
        headers = {"Authorization": f"Bearer {api_key}"}
    elif protocol == "anthropic-messages":
        if not api_key:
            raise RuntimeError("probe_model يحتاج مفتاح ANTHROPIC_API_KEY للتحقق الفعلي.")
        base = (base_url or definition.default_endpoint).rstrip("/")
        url = f"{base}/models"
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
    else:
        raise ValueError(f"بروتوكول بلا مسار تحقق: {protocol}")

    try:
        payload = fetch(url, headers)
        if not isinstance(payload, dict):
            raise ValueError("رد المزود ليس كائن JSON.")
    except Exception as error:
        return store.record(
            provider_id, model_id,
            verified=False,
            method=f"probe:{protocol}",
            evidence=f"{type(error).__name__}: {_strip_key(error, [api_key] if api_key else None)}",
            checks={},
        )

    checks: dict[str, Any] = {}
    evidence_parts: list[str] = []
    if protocol == "google-generate-content":
        token_limit = payload.get("inputTokenLimit")
        if isinstance(token_limit, int) and token_limit > 0:
            checks["context_window_tokens"] = token_limit
            evidence_parts.append(f"inputTokenLimit={token_limit}")
        supported = payload.get("supportedGenerationMethods")
        if isinstance(supported, list):
            checks["supported_generation_methods"] = [str(m) for m in supported][:20]
        verified = bool(checks.get("context_window_tokens"))
    elif protocol == "ollama-chat":
        names = [str(row.get("name", "")).split(":")[0]
                 for row in payload.get("models", []) if isinstance(row, dict)]
        verified = model_id in names or model_id.split(":")[0] in names
        evidence_parts.append("ollama /api/tags: " + ("found" if verified else "missing"))
    else:
        rows = payload.get("data") if isinstance(payload.get("data"), list) else payload.get("models")
        model_rows = [row for row in (rows or []) if isinstance(row, dict)]
        matched = next(
            (
                row for row in model_rows
                if str(row.get("id") or row.get("name") or "").strip() == model_id
            ),
            None,
        )
        verified = matched is not None
        if matched is not None:
            checks.update(_safe_model_metadata(matched))
            checks["matched_model_id"] = model_id
        evidence_parts.append(
            "models list: " + ("found " + model_id if verified else "missing " + model_id)
        )

    return store.record(
        provider_id, model_id,
        verified=bool(verified),
        method=f"probe:{protocol}",
        evidence="; ".join(evidence_parts) or "no capability fields returned",
        checks=checks,
    )


def probe_deepseek_account(
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: float = 10.0,
    transport: Callable[[str, dict], dict] | None = None,
) -> dict[str, Any]:
    """Read-only DeepSeek model-list and balance check; never persists the credential."""
    secret = str(api_key or os.getenv("DEEPSEEK_API_KEY", "")).strip()
    if not secret:
        raise RuntimeError("ضبط DEEPSEEK_API_KEY محليًا أولًا.")

    base = str(base_url or PROVIDER_REGISTRY["deepseek"].default_endpoint).rstrip("/")
    try:
        parsed = urllib.parse.urlsplit(base)
        _ = parsed.port
    except ValueError:
        raise ValueError("عنوان DeepSeek الأساسي غير صالح.") from None
    if (
        parsed.scheme.lower() != "https"
        or parsed.hostname != "api.deepseek.com"
        or parsed.port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError("عنوان فحص حساب DeepSeek يجب أن يكون HTTPS على api.deepseek.com.")

    fetch = transport or (
        lambda url, headers: _http_get_json_no_redirect(
            url, headers, timeout=max(1.0, float(timeout))
        )
    )
    headers = {"Authorization": f"Bearer {secret}"}
    checked_at = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())

    def get_json(path: str) -> tuple[dict | None, str]:
        try:
            payload = fetch(base + path, headers)
            if not isinstance(payload, dict):
                raise ValueError("رد DeepSeek ليس كائن JSON.")
            return payload, ""
        except Exception as error:
            return None, _strip_key(error, [secret])

    models_payload, models_error = get_json("/models")
    model_ids: list[str] = []
    model_catalog: list[dict[str, Any]] = []
    models_ok = False
    if models_payload is not None:
        rows = models_payload.get("data")
        if not isinstance(rows, list):
            rows = models_payload.get("models")
        if isinstance(rows, list):
            valid_model_rows = [
                row for row in rows if isinstance(row, dict) and str(row.get("id", "")).strip()
            ]
            model_catalog = [
                _safe_model_metadata(row) for row in valid_model_rows
            ]
            model_ids = [row["id"] for row in model_catalog[:100] if row.get("id")]
            models_ok = bool(valid_model_rows) and len(model_catalog) == len(valid_model_rows)

    balance_payload, balance_error = get_json("/user/balance")
    balance: dict[str, Any] = {
        "ok": False, "is_available": None, "balance_infos": [], "error": balance_error,
    }
    if balance_payload is not None:
        infos = balance_payload.get("balance_infos")
        safe_infos = []
        if isinstance(infos, list):
            for item in infos[:8]:
                if not isinstance(item, dict):
                    continue
                currency = str(item.get("currency", "")).upper()
                if currency not in {"CNY", "USD"}:
                    continue
                safe_infos.append({
                    "currency": currency,
                    "total_balance": str(item.get("total_balance", ""))[:40],
                    "granted_balance": str(item.get("granted_balance", ""))[:40],
                    "topped_up_balance": str(item.get("topped_up_balance", ""))[:40],
                })
        is_available = balance_payload.get("is_available")
        balance_ok = isinstance(is_available, bool) and isinstance(infos, list)
        balance = {
            "ok": balance_ok,
            "is_available": is_available if isinstance(is_available, bool) else None,
            "balance_infos": safe_infos,
            "error": "" if balance_ok else "صيغة رد الرصيد غير مكتملة.",
        }

    return {
        "provider_id": "deepseek",
        "checked_at": checked_at,
        "credential_present": True,
        "credential_valid": bool(models_ok or balance["ok"]),
        "models": {
            "ok": models_ok,
            "ids": model_ids[:100],
            "catalog": model_catalog[:100],
            "error": models_error,
        },
        "balance": balance,
    }


def advertised_spec(provider_id: str, model_id: str) -> dict | None:
    """السطر المعلن كما هو — claims بلا تحقق."""
    return MODEL_SPECS.get((str(provider_id), str(model_id)))


def verified_capabilities(
    provider_id: str,
    model_id: str,
    *,
    store: ModelVerificationStore | None = None,
) -> dict:
    """القدرات الفعلية القابلة للإعلان: أرقام من تحقق حقيقي فقط.

    قبل probe ناجح: verified=False وكل حقول الأرقام None — حتى لو وُجدت
    أرقام معلنة في MODEL_SPECS. الأرقام المعلنة تظهر في حقل advertised
    منفصل ومُعلَّم صراحة بأنها غير مُتحقق منها.
    """
    provider_id = str(provider_id)
    model_id = str(model_id)
    store = store or default_verification_store()
    spec = advertised_spec(provider_id, model_id) or {}
    record = store.get(provider_id, model_id) or {}
    checks = record.get("checks") or {}
    verified = bool(record.get("verified"))
    return {
        "provider_id": provider_id,
        "model_id": model_id,
        "verified": verified,
        "checked_at": record.get("checked_at"),
        "method": record.get("method"),
        "evidence": record.get("evidence"),
        "context_window_tokens": checks.get("context_window_tokens") if verified else None,
        "supported_generation_methods": checks.get("supported_generation_methods") if verified else None,
        "max_output_tokens": checks.get("max_output_tokens") if verified else None,
        "input_modalities": checks.get("input_modalities") if verified else None,
        "output_modalities": checks.get("output_modalities") if verified else None,
        "supported_effort_levels": checks.get("supported_effort_levels") if verified else None,
        "default_effort_level": checks.get("default_effort_level") if verified else None,
        "api_capability_protocols": checks.get("api_capability_protocols") if verified else None,
        "cost_usd_per_mtok_input": None,
        "cost_usd_per_mtok_output": None,
        "rate_limit_note": spec.get("rate_limit_note", ""),
        "image_input": (
            "image" in checks.get("input_modalities", [])
            if verified and isinstance(checks.get("input_modalities"), list)
            else (bool(spec.get("image_input")) if verified and provider_id != "deepseek" else False)
        ),
        "advertised_unverified": {
            "context_window_tokens": spec.get("context_window_tokens"),
            "max_output_tokens": spec.get("max_output_tokens"),
            "cost_usd_per_mtok_input": spec.get("cost_usd_per_mtok_input"),
            "cost_usd_per_mtok_output": spec.get("cost_usd_per_mtok_output"),
            "source": spec.get("source", ""),
        },
    }


def model_catalog(
    provider_id: str | None = None,
    *,
    store: ModelVerificationStore | None = None,
) -> list[dict]:
    """كتالوج لكل نموذج (للواجهة): معلن + حالة التحقق الفعلي."""
    store = store or default_verification_store()
    rows = []
    for (pid, mid), _spec in sorted(MODEL_SPECS.items()):
        if provider_id is not None and pid != provider_id:
            continue
        rows.append(verified_capabilities(pid, mid, store=store))
    return rows


__all__ = [
    "MODEL_SPECS",
    "ModelVerificationStore",
    "advertised_spec",
    "default_verification_store",
    "model_catalog",
    "probe_model",
    "probe_deepseek_account",
    "verified_capabilities",
]
