"""Resource-aware local/cloud routing advice; never silently changes provider."""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any


class HybridRuntime:
    def __init__(self, router: Any, timeout: float = 1.2):
        self.router = router
        self.timeout = max(0.3, min(float(timeout), 5.0))

    @staticmethod
    def resources() -> dict[str, Any]:
        try:
            import psutil
            vm = psutil.virtual_memory()
            return {"cpu_count": os.cpu_count() or 1, "ram_total_gb": round(vm.total / 1024**3, 2),
                    "ram_available_gb": round(vm.available / 1024**3, 2), "ram_percent": vm.percent}
        except Exception:
            return {"cpu_count": os.cpu_count() or 1, "ram_total_gb": None,
                    "ram_available_gb": None, "ram_percent": None}

    def local_models(self) -> list[dict[str, Any]]:
        endpoint = os.getenv("LOKY_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        try:
            request = urllib.request.Request(endpoint + "/api/tags", headers={"User-Agent": "LOKY/1.0"})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read(2 * 1024 * 1024).decode("utf-8"))
            models = data.get("models", []) if isinstance(data, dict) else []
            return [x for x in models if isinstance(x, dict)]
        except Exception:
            return []

    def recommend(self, purpose: str = "chat", *, privacy_mode: bool = False,
                  prefer_local: bool = False) -> dict[str, Any]:
        resources = self.resources()
        models = self.local_models()
        local_requested = bool(privacy_mode or prefer_local)
        selected = None
        if models:
            active = os.getenv("LOKY_OLLAMA_MODEL", self.router.DEFAULTS["ollama"][0])
            selected = next((m for m in models if m.get("name") == active or m.get("model") == active), models[0])
        if local_requested:
            if not selected:
                return {"available": False, "provider": "ollama", "reason": "الخصوصية أو تفضيل المحلي يتطلب Ollama محليًا، لكنه غير متاح الآن.",
                        "resources": resources, "local_models": []}
            model_gb = float(selected.get("size", 0)) / 1024**3
            available = resources.get("ram_available_gb")
            if available is not None and model_gb and available < max(1.5, model_gb * 0.8):
                return {"available": False, "provider": "ollama", "model": selected.get("name"),
                        "reason": "الذاكرة المتاحة أقل من تقدير حمل النموذج؛ لن أحوّل الطلب إلى السحابة في وضع الخصوصية.",
                        "resources": resources, "local_models": [m.get("name") for m in models]}
            return {"available": True, "provider": "ollama", "model": selected.get("name") or selected.get("model"),
                    "reason": "محلي؛ لا يحتاج إلى إرسال الطلب لمزود سحابي.", "resources": resources,
                    "local_models": [m.get("name") for m in models]}
        status = self.router.status()
        return {"available": bool(status.get("ready")), "provider": status.get("provider"),
                "model": status.get("model"), "reason": "المزود النشط الحالي؛ لم يتم تغييره تلقائيًا.",
                "resources": resources, "local_models": [m.get("name") for m in models]}

    def status_report(self) -> str:
        data = self.recommend()
        ram = data.get("resources", {})
        return (f"المزود الحالي: {data.get('provider')} / {data.get('model')}\n"
                f"حالة الاتصال: {'متاح' if data.get('available') else 'غير متاح'}\n"
                f"المعالج: {ram.get('cpu_count')} نواة | الذاكرة: {ram.get('ram_available_gb')} / {ram.get('ram_total_gb')} GB\n"
                f"نماذج Ollama المحلية: {', '.join(data.get('local_models', [])) or 'لا توجد نماذج مكتشفة'}\n"
                f"ملاحظة: {data.get('reason')}\nالتوجيه توصية فقط؛ لا يغير مزودك ولا يرسل بياناتك دون اختيارك.")
