# -*- coding: utf-8 -*-
"""قناة المزامنة الشبكية — المرحلة 2 (المواصفة 10.10: مزامنة اختيارية والعمل المحلي أساس).

طبقة نقل فوق قناة الملف نفسها: نفس حمولة `veio_study_sync` ونفس قواعد الدمج —
الفارق أن النقل عبر رابط VEIO الآمن (LinkManager) بين جهازين مربوطين صراحةً،
بصلاحية `study:sync` يمنحها المالك لجهازه الآخر فقط. بلا سحابة ولا مزامنة تلقائية:
لا يحدث أي نقل إلا بنداء صريح من الطرف المستدعي، والعمل المحلي هو الأساس دائمًا.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

import study_sync


class SyncLinkError(RuntimeError):
    """رفض صادق لقناة الرابط: تعذر الاتصال أو رفض الخادم أو حمولة فاسدة."""


def _request(method: str, url: str, token: str, body: dict | None = None,
             *, timeout: float = 30.0) -> dict[str, Any]:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", f"Bearer {token}")
    if data:
        request.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = str(json.loads(exc.read().decode("utf-8")).get("error", ""))[:200]
        except Exception:  # noqa: BLE001 - جسم الخطأ قد لا يكون JSON
            detail = ""
        raise SyncLinkError(f"رفض الرابط الطلب (رمز {exc.code}): {detail or 'بلا تفاصيل'}") from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise SyncLinkError(f"تعذر الوصول لرابط المزامنة: {type(exc).__name__}") from exc


def pull_sync(host: str, port: int, token: str, suite: Any, *, device: str = "") -> dict[str, Any]:
    """سحب حمولة مزامنة من جهازك الآخر ودمجها محليًا — بنفس قواعد ونسخ الدمج المعلنة."""
    base = f"http://{str(host).strip()}:{int(port)}"
    response = _request("GET", f"{base}/v1/study/sync", token)
    payload = response.get("payload") if isinstance(response, dict) else None
    if payload is None:
        raise SyncLinkError("رد الرابط بلا حمولة مزامنة صالحة.")
    report = study_sync.import_sync_payload(suite, payload)
    return {"direction": "pull", "from_device": report.get("device", ""),
            "entities": report.get("entities", {}), "backups": report.get("backups", {}),
            "applied": report.get("applied", False)}


def push_sync(host: str, port: int, token: str, suite: Any, *, device: str = "") -> dict[str, Any]:
    """دفع حمولة مزامنتك المحلية إلى جهازك الآخر — الدمج يحدث عند الطرف الآخر بقواعده المعلنة."""
    base = f"http://{str(host).strip()}:{int(port)}"
    payload = study_sync.build_sync_payload(suite, device=device)
    response = _request("POST", f"{base}/v1/study/sync", token, {"payload": payload})
    report = response.get("report") if isinstance(response, dict) else None
    if not isinstance(report, dict):
        raise SyncLinkError("رد الرابط بلا تقرير دمج صالح.")
    return {"direction": "push", "to_device": str(payload.get("device", "")),
            "entities": report.get("entities", {}), "backups": report.get("backups", {}),
            "applied": report.get("applied", False)}
