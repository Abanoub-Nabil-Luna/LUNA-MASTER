# -*- coding: utf-8 -*-
"""Multi-Provider Team — توزيع أدوار مهمة واحدة على مزودين مختلفين (المرحلة 3).

المبدأ الصارم (قاعدة المالك رقم 11): لا configure عالمي أثناء الطلبات المتزامنة.
التوجيه يتم لكل طلب عبر purpose فقط: ModelRouter يقرأ LOKY_TASK_PROVIDER_MAP
(هدف → مزود) داخل complete() نفسها بلا أي تعديل حالة عالمي. لا موجّه ثانٍ
ولا نسخ مفاتيح — كل نداء يمر عبر الموجّه الحالي.

* الوضع الافتراضي: لا يُستدعى هذا النظام إطلاقًا — المحادثة العادية تبقى على
  المزود المختار (أسرع وأرخص).
* الوضع الاختياري: المستخدم يفعّل Team لمهمة واحدة، فتُوزَّع الأدوار على
  المزودين الجاهزين فعلًا (مفتاح موجود أو Ollama محلي)، بلا ادعاء توافر وهمي.
* الخصوصية: allow_cloud يمر كما هو من بوابة LUNA المركزية — في الوضع
  المحلي-فقط يُرفض كل مسار سحابي من is_ready نفسها.
* ذاكرة الجهاز (8GB): أي مسار Ollama يُشغَّل تتابعيًا دائمًا — لا نماذج محلية
  ثقيلة بالتوازي؛ التوازي السحابي محدود بثلاثة خيوط.
* الصدق: مزود فاشل لا يوقف البقية، ولا تُسجَّل مسودة ناقصة كأنها مكتملة،
  والتعارضات الرقمية تُكشف محليًا عبر loky_agents.numeric_conflicts.
"""
from __future__ import annotations

import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from loky_agents import AGENTS, numeric_conflicts
from loky_safety_net import sanitize_log_text

SYNTHESIS_PURPOSE = "team_synthesis"
ROLE_PURPOSES = {role: "team_" + role for role in
                 ("planner", "researcher", "analyst", "web", "code_reviewer")}
DEFAULT_ROLES = ("researcher", "analyst")
MAX_PARALLEL = 3

ROLE_PROMPTS = {
    "planner": "أنت مخطط. قسّم المهمة إلى خطوات مرتبة بمعايير نجاح واضحة.",
    "researcher": "أنت باحث دقيق. فرّق بين المعلوم والمرجّح، واذكر حدود معلوماتك.",
    "analyst": "أنت محلل. اشرح الافتراضات واحسب بدقة واذكر حدود الاستنتاج.",
    "web": "أنت متخصص ويب. قارن المصادر ونبّه على التناقضات والقِدم.",
    "code_reviewer": "أنت مراجع كود مستقل. اذكر لكل ملاحظة دليلها وأثرها.",
}


class MultiProviderTeamError(ValueError):
    """خطأ عقد فريق المزودين — يُرفع قبل أي نداء شبكي."""


def task_provider_map() -> dict:
    """قراءة خريطة purpose → مزود من البيئة (آلية الموجّه الحالي نفسها)."""
    raw = os.getenv("LOKY_TASK_PROVIDER_MAP", "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return {}
    return dict(parsed) if isinstance(parsed, dict) else {}


def providers_with_credentials(router: Any) -> list:
    """المزودون الذين لديهم دليل إعداد فعلي (مفتاح بيئة أو مسار أساسي أو Ollama).

    قراءة صرفة من سجل المزود الحالي — لا اتصال شبكة ولا ادعاء جاهزية.
    """
    found: list = []
    primary = str(getattr(router, "provider", "") or "")
    key_envs = dict(getattr(type(router), "KEY_ENVS", {}) or {})
    for name in sorted(key_envs):
        env = key_envs.get(name)
        if env and str(os.getenv(env, "")).strip():
            found.append(name)
    try:
        if primary and router.api_key() and primary not in found:
            found.insert(0, primary)
    except Exception:
        pass
    if "ollama" in list(getattr(router, "fallbacks", []) or []) and "ollama" not in found:
        found.append("ollama")
    return found


def purpose_provider(purpose: str, router: Any) -> str:
    """المزود الذي سيمسك هذا الهدف فعليًا — كما يفعل الموجّه الحالي."""
    return str(task_provider_map().get(purpose) or getattr(router, "provider", "") or "")


class MultiProviderTeam:
    """جولة أدوار واحدة فوق الموجّه الحالي: مسودات متوازية + مقارنة + تجميع."""

    def __init__(self, router: Any, allow_cloud_fn: Callable[[], bool] | None = None,
                 max_parallel: int = MAX_PARALLEL) -> None:
        if router is None:
            raise MultiProviderTeamError("ModelRouter مطلوب — لا موجّه ثانٍ.")
        self.router = router
        self._allow_cloud_fn = allow_cloud_fn or (lambda: True)
        self.max_parallel = max(1, min(int(max_parallel), MAX_PARALLEL))

    def availability(self) -> dict:
        """تقرير صدق: كل دور → مزوده الفعلي وجاهزيته (بلا اتصال شبكة)."""
        allow_cloud = bool(self._allow_cloud_fn())
        rows: list = []
        for role in sorted(ROLE_PURPOSES):
            purpose = ROLE_PURPOSES[role]
            try:
                ready = bool(self.router.is_ready(purpose, allow_cloud=allow_cloud))
            except Exception:
                ready = False
            rows.append({"role": role, "purpose": purpose,
                         "provider": purpose_provider(purpose, self.router),
                         "ready": ready})
        try:
            synthesis_ready = bool(self.router.is_ready(SYNTHESIS_PURPOSE, allow_cloud=allow_cloud))
        except Exception:
            synthesis_ready = False
        return {"allow_cloud": allow_cloud, "roles": rows,
                "synthesis": {"purpose": SYNTHESIS_PURPOSE,
                              "provider": purpose_provider(SYNTHESIS_PURPOSE, self.router),
                              "ready": synthesis_ready},
                "credentialled_providers": providers_with_credentials(self.router)}

    def run_roundtable(self, task: str, roles: tuple = DEFAULT_ROLES, context: str = "",
                       temperature: float = 0.7, max_tokens: int = 1500) -> dict:
        """جولة واحدة: مسودة لكل دور، فحص تعارضات، ثم تجميع نهائي.

        يُستدعى فقط عند تفعيل Team لمهمة واحدة — لا يُشغَّل تلقائيًا أبدًا.
        """
        task_text = str(sanitize_log_text(str(task or ""))).strip()
        if not task_text:
            raise MultiProviderTeamError("المهمة مطلوبة.")
        bad = [role for role in roles if role not in ROLE_PURPOSES]
        if bad:
            raise MultiProviderTeamError("أدوار غير مدعومة: " + ", ".join(bad))
        allow_cloud = bool(self._allow_cloud_fn())
        selected = []
        for role in roles:
            purpose = ROLE_PURPOSES[role]
            selected.append((role, purpose, purpose_provider(purpose, self.router)))
        ready_pairs = []
        for role, purpose, provider in selected:
            try:
                if self.router.is_ready(purpose, allow_cloud=allow_cloud):
                    ready_pairs.append((role, purpose, provider))
            except Exception:
                continue
        if not ready_pairs:
            return {"status": "unavailable", "note": "لا يوجد مزود جاهز لأي دور — راجع مفاتيح الإعداد.",
                    "drafts": [], "conflicts": [], "synthesis": "", "synthesis_error": "",
                    "synthesis_provider": "", "providers_used": []}
        # كل الأدوار تُشغَّل حتى لو كان مزودها غير جاهز: فشل دور يُسجَّل كخطأ
        # في مسودته ولا يُسقط بقية الجولة.
        drafts = self._collect_drafts(task_text, selected, context, temperature, max_tokens, allow_cloud)
        ok_drafts = {d["role"]: d["text"] for d in drafts if d["status"] == "ok"}
        conflicts = numeric_conflicts(ok_drafts) if len(ok_drafts) >= 2 else []
        synthesis, synthesis_error, synthesis_provider = "", "", ""
        if ok_drafts:
            synthesis, synthesis_error, synthesis_provider = self._synthesize(
                task_text, ok_drafts, allow_cloud)
        distinct = sorted({p for _, _, p in ready_pairs})
        if len(distinct) == 1:
            status = "single_path"
            note = "كل الأدوار استخدمت المزود نفسه — فعّل LOKY_TASK_PROVIDER_MAP لتوزيع مزودين مختلفين."
        else:
            status = "multi_provider"
            note = ""
        return {"status": status, "note": note, "drafts": drafts, "conflicts": conflicts,
                "synthesis": synthesis, "synthesis_error": synthesis_error,
                "synthesis_provider": synthesis_provider, "providers_used": distinct}

    def _collect_drafts(self, task_text: str, pairs: list, context: str,
                        temperature: float, max_tokens: int, allow_cloud: bool) -> list:
        drafts: list = [None] * len(pairs)  # type: ignore[list-item]

        def run_one(index: int) -> None:
            role, purpose, provider = pairs[index]
            entry = {"role": role, "purpose": purpose, "provider": provider,
                     "status": "error", "text": "", "error": ""}
            user_text = (str(context).strip() + "\n\n" if str(context).strip() else "") + task_text
            messages = [{"role": "system", "content": ROLE_PROMPTS.get(role, "")},
                        {"role": "user", "content": user_text}]
            try:
                reply = self.router.complete(messages, temperature=temperature,
                                             max_tokens=max_tokens, purpose=purpose,
                                             allow_cloud=allow_cloud)
                entry["text"] = str(sanitize_log_text(str(reply or ""))).strip()
                if entry["text"]:
                    entry["status"] = "ok"
                else:
                    entry["status"] = "empty"
                    entry["error"] = "EmptyResponse"
            except Exception as exc:
                entry["error"] = type(exc).__name__[:80]
            drafts[index] = entry

        local_only = any(provider == "ollama" for _, _, provider in pairs)
        if local_only or self.max_parallel <= 1 or len(pairs) == 1:
            for index in range(len(pairs)):
                run_one(index)
        else:
            workers = min(self.max_parallel, len(pairs))
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="luna-mpt") as pool:
                list(pool.map(run_one, range(len(pairs))))
        return [d for d in drafts if d is not None]

    def _synthesize(self, task_text: str, ok_drafts: dict, allow_cloud: bool) -> tuple:
        parts = ["### " + role + "\n" + str(text)[:3000] for role, text in ok_drafts.items()]
        messages = [
            {"role": "system",
             "content": "أنت منسّق فريق المزودين. اجمع أفضل ما في المسودات في إجابة واحدة متماسكة، "
                        "واذكر التعارضات صراحة، ولا تخترع معلومات غير موجودة في المسودات."},
            {"role": "user", "content": "المهمة:\n" + task_text + "\n\nالمسودات:\n" + "\n\n".join(parts)},
        ]
        provider = purpose_provider(SYNTHESIS_PURPOSE, self.router)
        try:
            reply = self.router.complete(messages, temperature=0.5, max_tokens=2000,
                                         purpose=SYNTHESIS_PURPOSE, allow_cloud=allow_cloud)
            text = str(sanitize_log_text(str(reply or ""))).strip()
            return text, ("" if text else "EmptyResponse"), provider
        except Exception as exc:
            return "", type(exc).__name__[:80], provider


__all__ = ["MultiProviderTeam", "MultiProviderTeamError", "ROLE_PURPOSES",
           "SYNTHESIS_PURPOSE", "DEFAULT_ROLES", "task_provider_map",
           "providers_with_credentials", "purpose_provider"]
