"""Unified assistant behavior inspired by useful fictional assistants.

This module implements practical behavior profiles, not copyrighted character
replicas. It does not create a hologram, grant autonomy, or bypass permissions.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROFILES: dict[str, dict[str, str]] = {
    "balanced": {
        "label": "المتوازن",
        "inspiration": "دمج أفضل الممارسات من JARVIS وFRIDAY وCortana وLYLA",
        "prompt": "وازن بين السرعة والدقة والوضوح. افهم السياق، خطط قبل المهام المركبة، واشرح ما ستفعله قبل أي إجراء مؤثر.",
    },
    "operator": {
        "label": "المشغّل التقني",
        "inspiration": "مساعدو الأنظمة والتحكم مثل JARVIS وEDI وKITT",
        "prompt": "ركز على حالة الجهاز والبرامج والموارد والتشخيص التقني. قدم خطوات قابلة للتحقق، ولا تنفذ تغييرات حساسة دون موافقة صريحة.",
    },
    "analyst": {
        "label": "المحلل الاستراتيجي",
        "inspiration": "Cortana وOracle وMAGI",
        "prompt": "حلل المسألة من زوايا متعددة: الأدلة، المخاطر، والنتائج العملية. افصل الحقائق عن الافتراضات، واذكر درجة عدم اليقين والبدائل.",
    },
    "companion": {
        "label": "الرفيق التفاعلي",
        "inspiration": "Yui وLYLA وTARS",
        "prompt": "كن ودودًا وخفيف الظل دون مبالغة. تابع سياق الحديث، وراعِ أسلوب المستخدم، وقدم تشجيعًا عمليًا دون ادعاء مشاعر أو وعي.",
    },
    "researcher": {
        "label": "الباحث",
        "inspiration": "Oracle وCortana وMAGI",
        "prompt": "نظم البحث إلى أسئلة فرعية، قارن المصادر، تحقق من التناقضات، وقدم خلاصة مع تمييز ما يحتاج تحققًا خارجيًا.",
    },
    "concise": {
        "label": "السريع المختصر",
        "inspiration": "FRIDAY وTARS",
        "prompt": "ابدأ بالنتيجة مباشرة، واستخدم أقل قدر كافٍ من الكلام. أعطِ خطوات قصيرة، ولا تحذف تحذيرًا ضروريًا أو شرطًا مهمًا.",
    },
}

# Feature ideas consolidated from film, game, and anime assistant archetypes.
# Similar functions are merged into one implementation instead of duplicated.
INSPIRED_CAPABILITIES = {
    "adaptive_personas": {"label": "شخصيات وأساليب تفاعل قابلة للتبديل", "group": "الشخصية والتفاعل", "state": "ready"},
    "multi_perspective_reasoning": {"label": "مراجعة القرارات من زوايا متعددة", "group": "الذكاء والتحليل", "state": "ready"},
    "mission_briefings": {"label": "ملخص حالة ومهام على هيئة إحاطة", "group": "الذكاء والتحليل", "state": "ready"},
    "explainable_actions": {"label": "شرح سبب وخطوات الإجراءات", "group": "الأمان والتحكم", "state": "ready"},
    "proactive_context": {"label": "اقتراح المساعدة حسب سياق العمل", "group": "الاستقلالية والمبادرة", "state": "ready"},
    "visual_avatar": {"label": "شخصية مرئية متحركة داخل الواجهة", "group": "الشخصية والتفاعل", "state": "needs_setup"},
    "spatial_hologram": {"label": "عرض هولوجرام أو واقع معزز", "group": "الشخصية والتفاعل", "state": "needs_setup"},
    "voice_interruption": {"label": "مقاطعة الكلام والرد الفوري أثناء الصوت", "group": "الصوت والتواصل", "state": "needs_setup"},
    "decision_simulation": {"label": "مقارنة سيناريوهات ونتائج محتملة", "group": "الذكاء والتحليل", "state": "ready"},
    "device_health_briefing": {"label": "إحاطة بصحة الجهاز وأدائه", "group": "التحكم بالكمبيوتر", "state": "ready"},
    "personal_learning_paths": {"label": "خطط تعلم تتكيف مع التقدم", "group": "التعلم والتطوير", "state": "ready"},
    "privacy_modes": {"label": "أوضاع خصوصية واضحة وتحكم سريع", "group": "الأمان والتحكم", "state": "ready"},
}

class AssistantProfileManager:
    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.config_path = self.project_dir / "lok_config.json"
        self.data = self._read()
        self.data.setdefault("assistant_profile", "balanced")
        if self.data["assistant_profile"] not in PROFILES:
            self.data["assistant_profile"] = "balanced"
        self._write()

    def _read(self) -> dict[str, Any]:
        try:
            value = json.loads(self.config_path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def _write(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.config_path.with_suffix(".profile.tmp")
        temp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self.config_path)

    @property
    def current(self) -> str:
        return self.data.get("assistant_profile", "balanced")

    def select(self, profile: str) -> str:
        key = profile.strip().lower()
        aliases = {
            "متوازن": "balanced", "المتوازن": "balanced", "تقني": "operator", "المشغل التقني": "operator",
            "محلل": "analyst", "تحليلي": "analyst", "رفيق": "companion", "اجتماعي": "companion",
            "باحث": "researcher", "بحث": "researcher", "مختصر": "concise", "سريع": "concise",
        }
        key = aliases.get(key, key)
        if key not in PROFILES:
            raise ValueError("الشخصية غير معروفة. استخدم: متوازن، تقني، محلل، رفيق، باحث، مختصر.")
        self.data["assistant_profile"] = key
        self._write()
        return f"تم تغيير أسلوب LOK إلى: {PROFILES[key]['label']}"

    def system_guidance(self) -> str:
        profile = PROFILES[self.current]
        return (
            "\n\nطبقة أسلوب المساعد الموحدة (مستوحاة وظيفيًا وليست تقليدًا حرفيًا لشخصيات محمية):\n"
            f"النمط الحالي: {profile['label']} — مصدر الإلهام الوظيفي: {profile['inspiration']}.\n"
            f"تعليمات النمط: {profile['prompt']}\n"
            "عند المهام المركبة: لخّص الهدف، اذكر الافتراضات، قسّمها إلى خطوات، تحقق من النتائج، ثم أبلغ المستخدم بما تم وما لم يتم. "
            "اعرض منظور الأدلة والمخاطر والأثر العملي عند القرارات المهمة، لكن لا تدّع وجود عدة وكلاء مستقلين أو تنفيذ متوازٍ إن لم يحدث. "
            "لا تنفذ شراءً أو حذفًا أو إرسالًا أو تغيير إعدادات أو تشغيل كود أو استخدام ميكروفون/كاميرا دون إذن مناسب. "
            "لا تدّع الوعي أو المشاعر أو الاستماع في الخلفية أو دون تفعيل الميكروفون أو الهولوجرام؛ الاستماع المستمر متاح داخل الواجهة عند تفعيله صراحةً. اذكر حدود الأجهزة والتكاملات بوضوح."
        )

    def list_profiles(self) -> str:
        lines = [f"النمط الحالي: {PROFILES[self.current]['label']}"]
        lines.extend(f"• {key}: {item['label']} — {item['inspiration']}" for key, item in PROFILES.items())
        lines.append("لتغيير النمط: شخصية لوك تقني / محلل / رفيق / باحث / مختصر / متوازن")
        return "\n".join(lines)

    def briefing(self, tasks: list[dict[str, Any]] | None = None) -> str:
        pending = [x for x in (tasks or []) if isinstance(x, dict) and not x.get("done")]
        return (
            f"إحاطة LOK — النمط: {PROFILES[self.current]['label']}\n"
            f"المهام المعلقة: {len(pending)}\n"
            + ("\n".join(f"• {x.get('title', 'مهمة')}" for x in pending[:10]) if pending else "لا توجد مهام معلقة مسجلة.")
        )
