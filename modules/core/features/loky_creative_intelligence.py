# -*- coding: utf-8 -*-
"""الذكاء الإبداعي (النظام 33): توليد أفكار نصي بتنويع استراتيجيات — قابل للاختبار.

تنفيذ صغير كما يطلب التدقيق: ست استراتيجيات تنويع حتمية تعمل محليًا بلا
نموذج وبلا شبكة، وأي توليد بالنموذج يتم عبر مولّد يحقنه المستدعي
(prompt -> list[str]) — وعدّادا model_calls/model_errors يعكسان الحقيقة.

قاعدة الصدق: الأفكار المحلية قوالب تفكير صريحة لا ادعاء عبقرية؛ الأفكار
القادمة من نموذج تُوسَم بمصدرها؛ فشل المولّد يرجع إلى القوالب المحلية
ويُعلَن في model_errors ولا يُخفى.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

FEATURE_ID = "LOKY-033"
FEATURE_NAME = "الذكاء الإبداعي"

MAX_TOPIC_CHARS = 200
MAX_IDEA_CHARS = 4000
MAX_PER_STRATEGY = 10

# استراتيجيات التنويع: كل واحدة زاوية مختلفة فعليًا لا إعادة صياغة.
STRATEGIES: dict[str, str] = {
    "inversion": "اقلب الافتراض",
    "combination": "اجمع مجالين بعيدين",
    "scaling": "كبّرها أو صغّرها",
    "transfer": "انقلها إلى سياق آخر",
    "elimination": "احذف الجوهر واستبدله",
    "perspective": "انظر بعين مستخدم مختلف",
}

_TEMPLATES: dict[str, list[str]] = {
    "inversion": [
        "لو عكسنا الافتراض الأساسي في «{topic}» — إيه أول تجربة صغيرة تثبت أن العكس ممكن؟",
        "صمّم «{topic}» بحيث يفشل بأقل ضرر: إيه أرخص خطوة لاختبار هذا الفشل؟",
    ],
    "combination": [
        "ادمج «{topic}» مع مجال بعيد عنه تمامًا (رياضة، مطبخ، موسيقى) — إيه أول منتج يطلع؟",
        "إيه عادة من مجال آخر لو نقلتها لـ«{topic}» هتغير نتيجته؟",
    ],
    "scaling": [
        "لو صغّرنا «{topic}» لأصغر نسخة تُنجز في 10 دقائق — شكلها إيه؟",
        "لو كبّرنا «{topic}» ×100 مستخدم — أول حاجة تنكسر إيه؟",
    ],
    "transfer": [
        "أين نجح حل شبيه بـ«{topic}» في سياق مختلف؟ انقله حرفيًا واختبره.",
        "لو استُخدم «{topic}» في مكان غير المتوقع له — إيه أول استخدام جديد؟",
    ],
    "elimination": [
        "احذف أهم ميزة في «{topic}» — إيه البديل الذي يعوّضها؟",
        "إيه الخطوة في «{topic}» اللي لو حذفناها يبقى الشغل أسرع بلا ضرر؟",
    ],
    "perspective": [
        "أعمى مستخدم جديد لـ«{topic}» من الصفر: أول سؤال هيسأله إيه؟",
        "أكثر مستخدم انزعاجًا من «{topic}» — إيه أصغر تغيير يرضيه؟",
    ],
}

_VALID_SOURCES = {"manual", "local", "model"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class IdeaLab:
    """مختبر أفكار محلي: توليد بستراتيجيات متنوعة + سجل أفكار صادق."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - ملف تالف/غائب يعني «لا سجل بعد»
            return {"next_id": 1, "ideas": []}
        if not isinstance(data, dict):
            return {"next_id": 1, "ideas": []}
        ideas = data.get("ideas")
        if not isinstance(ideas, list):
            ideas = []
        try:
            next_id = int(data.get("next_id", len(ideas) + 1))
        except (TypeError, ValueError):
            next_id = len(ideas) + 1
        return {
            "next_id": max(1, next_id),
            "ideas": [item for item in ideas if isinstance(item, dict)],
        }

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    @staticmethod
    def _prompt(topic: str, strategy: str, count: int) -> str:
        name = STRATEGIES[strategy]
        return (
            f"استخدم استراتيجية «{name}» لتوليد {count} أفكار ملموسة حول: {topic}. "
            "أعد قائمة نصية فقط، فكرة في سطر، بلا مقدمات."
        )

    def generate(self, topic, *, strategies=None, per_strategy=2, generator=None) -> dict:
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            raise ValueError("موضوع الفكرة لا يكون فارغًا.")
        if len(clean_topic) > MAX_TOPIC_CHARS:
            raise ValueError(f"الموضوع لا يتجاوز {MAX_TOPIC_CHARS} حرفًا.")
        per = int(per_strategy)
        if not 1 <= per <= MAX_PER_STRATEGY:
            raise ValueError(f"per_strategy يجب أن يكون بين 1 و{MAX_PER_STRATEGY}.")
        wanted = list(STRATEGIES) if strategies is None else list(strategies)
        unknown = [s for s in wanted if s not in STRATEGIES]
        if unknown:
            raise ValueError(f"استراتيجيات غير معروفة: {', '.join(map(str, unknown))}")

        data = self._load()
        model_calls = 0
        model_errors = 0
        recorded: list[dict] = []
        for strategy in wanted:
            ideas: list[str] = []
            source = "local"
            if generator is not None:
                model_calls += 1
                try:
                    raw = generator(self._prompt(clean_topic, strategy, per))
                    ideas = [str(x).strip() for x in (raw or []) if str(x or "").strip()]
                except Exception:  # noqa: BLE001 - فشل النموذج لا يمنع التوليد المحلي
                    model_errors += 1
                if ideas:
                    source = "model"
            if not ideas:
                ideas = [template.format(topic=clean_topic) for template in _TEMPLATES[strategy]]
            for text in ideas[:per]:
                record = {
                    "id": data["next_id"],
                    "topic": clean_topic,
                    "strategy": strategy,
                    "text": text[:MAX_IDEA_CHARS],
                    "status": "raw",
                    "source": source,
                    "created_at": _now(),
                }
                data["next_id"] += 1
                data["ideas"].append(record)
                recorded.append(record)
        self._save(data)
        return {
            "topic": clean_topic,
            "count": len(recorded),
            "model_calls": model_calls,
            "model_errors": model_errors,
            "ideas": recorded,
        }

    def record(self, topic, strategy, text, *, source="manual") -> dict:
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            raise ValueError("موضوع الفكرة لا يكون فارغًا.")
        if strategy not in STRATEGIES:
            raise ValueError(f"استراتيجية غير معروفة: {strategy}")
        clean_text = str(text or "").strip()
        if not clean_text:
            raise ValueError("نص الفكرة لا يكون فارغًا.")
        if len(clean_text) > MAX_IDEA_CHARS:
            raise ValueError(f"نص الفكرة لا يتجاوز {MAX_IDEA_CHARS} حرفًا.")
        if source not in _VALID_SOURCES:
            raise ValueError(f"المصدر يكون أحد: {', '.join(sorted(_VALID_SOURCES))}")
        data = self._load()
        record_item = {
            "id": data["next_id"],
            "topic": clean_topic,
            "strategy": strategy,
            "text": clean_text,
            "status": "raw",
            "source": source,
            "created_at": _now(),
        }
        data["next_id"] += 1
        data["ideas"].append(record_item)
        self._save(data)
        return record_item

    def list_ideas(self, *, topic=None, strategy=None, status=None) -> list[dict]:
        if strategy is not None and strategy not in STRATEGIES:
            raise ValueError(f"استراتيجية غير معروفة: {strategy}")
        if status is not None and status not in {"raw", "selected", "rejected"}:
            raise ValueError("الحالة تكون: raw أو selected أو rejected.")
        result = []
        for idea in self._load()["ideas"]:
            if topic is not None and idea.get("topic") != topic:
                continue
            if strategy is not None and idea.get("strategy") != strategy:
                continue
            if status is not None and idea.get("status") != status:
                continue
            result.append(idea)
        return result

    def decide(self, idea_id, decision) -> dict | None:
        if decision not in {"raw", "selected", "rejected"}:
            raise ValueError("القرار يكون: raw أو selected أو rejected.")
        data = self._load()
        for idea in data["ideas"]:
            if idea.get("id") == int(idea_id):
                idea["status"] = decision
                idea["decided_at"] = _now()
                self._save(data)
                return idea
        return None

    def stats(self) -> dict:
        ideas = self._load()["ideas"]
        by_strategy = {name: 0 for name in STRATEGIES}
        selected = 0
        from_model = 0
        for idea in ideas:
            if idea.get("strategy") in by_strategy:
                by_strategy[idea["strategy"]] += 1
            if idea.get("status") == "selected":
                selected += 1
            if idea.get("source") == "model":
                from_model += 1
        return {
            "total": len(ideas),
            "by_strategy": by_strategy,
            "selected": selected,
            "ideas_from_model": from_model,
        }
